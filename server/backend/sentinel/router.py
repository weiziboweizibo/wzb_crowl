"""SENTINEL-OSINT FastAPI 路由

挂载到主应用的 /sentinel/* 路径下。
认证方式与主后端一致：Authorization: Bearer password

路由列表：
    POST /sentinel/investigate       — 启动调查（Scope→Research→Reflect→Resolve→Write）
    GET  /sentinel/investigations     — 列出调查记录
    GET  /sentinel/investigation/{id} — 获取调查详情
    GET  /sentinel/audit/{case_id}    — 审计日志
    GET  /sentinel/health             — 健康检查
    GET  /sentinel/tools              — 工具列表
    GET  /sentinel/agents             — Agent 列表
    GET  /sentinel/info               — 系统信息
    GET  /sentinel/graph/{case_id}    — Neo4j 图谱查询（新增）
    POST /sentinel/leak/search        — 泄露库直接查询（新增）
    POST /sentinel/face/search        — 人脸搜索（新增）
    POST /sentinel/vrag/search        — VRAG 多跳视觉搜索（新增）
    POST /sentinel/case/create        — 创建合规 case（新增）
"""
import asyncio
import sys
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import Optional

# 确保能 import 主后端 config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg

from .config import (
    SEARXNG_URL,
    SENTINEL_DB_PATH,
    SENTINEL_DATA_DIR,
    ETHICAL_GUARDRAILS_ENABLED,
    POSTGRES_DSN,
    REDIS_URL,
    RATE_LIMIT_PER_CASE,
)
from .models import InvestigationRequest
from .storage import get_investigation, list_audit_logs, list_investigations
from .sub_agents import AGENT_REGISTRY, list_agents
from .supervisor import Supervisor
from .tool_wrappers import TOOL_REGISTRY, list_tools

router = APIRouter(prefix="/sentinel", tags=["sentinel"])

# 全局 Supervisor 实例（轻量，无状态）
_supervisor: Supervisor = None


def _get_supervisor() -> Supervisor:
    """获取 Supervisor 单例"""
    global _supervisor
    if _supervisor is None:
        _supervisor = Supervisor()
    return _supervisor


def _check_auth(request: Request) -> bool:
    """检查 API Key"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return False
    return auth[7:] == cfg.API_KEY


def _require_auth(request: Request) -> None:
    """要求认证，否则抛 401"""
    if not _check_auth(request):
        raise HTTPException(status_code=401, detail="Invalid API key")


# ============================================
# 调查端点
# ============================================
@router.post("/investigate")
async def investigate(req: InvestigationRequest, request: Request):
    """启动一次 OSINT 调查（需认证）"""
    _require_auth(request)
    if not req.authorized:
        raise HTTPException(status_code=403, detail="调查未授权")
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="查询内容不能为空")

    supervisor = _get_supervisor()
    report = await supervisor.investigate(req)
    return report.model_dump()


@router.get("/investigations")
async def get_investigations(request: Request, limit: int = 20):
    """列出最近的调查记录（需认证）"""
    _require_auth(request)
    limit = max(1, min(limit, 200))
    results = await asyncio.to_thread(list_investigations, limit)
    return {"investigations": results, "count": len(results)}


@router.get("/investigation/{inv_id}")
async def get_investigation_detail(inv_id: str, request: Request):
    """获取调查详情（需认证）"""
    _require_auth(request)
    result = await asyncio.to_thread(get_investigation, inv_id)
    if result is None:
        raise HTTPException(status_code=404, detail="调查记录不存在")
    return result


# ============================================
# 审计日志
# ============================================
@router.get("/audit/{case_id}")
async def get_audit_logs(case_id: str, request: Request, limit: int = 50):
    """获取指定案件的审计日志（需认证）"""
    _require_auth(request)
    limit = max(1, min(limit, 500))
    results = await asyncio.to_thread(list_audit_logs, case_id, limit)
    return {"case_id": case_id, "logs": results, "count": len(results)}


# ============================================
# 健康检查 / 元数据（无需认证）
# ============================================
@router.get("/health")
async def health():
    """健康检查：DB / LLM / SearXNG / 工具状态"""
    # DB 检查
    db_ok = SENTINEL_DB_PATH.parent.exists()

    # SearXNG 检查
    searxng_ok = False
    try:
        import httpx
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
            resp = await client.get(f"{SEARXNG_URL}/")
            searxng_ok = resp.status_code == 200
    except Exception:
        searxng_ok = False

    # 工具可用性
    tools = list_tools()
    tools_ok = {
        t["name"]: t["available"]
        for t in tools
    }

    return {
        "status": "ok",
        "service": "sentinel-osint",
        "timestamp": time.time(),
        "db_path": str(SENTINEL_DB_PATH),
        "db_ok": db_ok,
        "searxng_url": SEARXNG_URL,
        "searxng_ok": searxng_ok,
        "tools": tools_ok,
    }


@router.get("/tools")
async def tools_endpoint():
    """工具列表及可用性（无需认证）"""
    return {"tools": list_tools()}


@router.get("/agents")
async def agents_endpoint():
    """Agent 列表（无需认证）"""
    return {"agents": list_agents()}


@router.get("/info")
async def info():
    """SENTINEL 系统信息（无需认证）"""
    return {
        "name": "SENTINEL-OSINT",
        "version": "2.0.0",
        "data_dir": str(SENTINEL_DATA_DIR),
        "db_path": str(SENTINEL_DB_PATH),
        "tools_count": len(TOOL_REGISTRY),
        "agents_count": len(AGENT_REGISTRY),
        "services": {
            "compreface": "http://localhost:3300",
            "whisper": "http://localhost:8100",
            "clip": "http://localhost:8101",
            "dump_hub": "http://localhost:8001",
            "leaky": "http://localhost:8002",
            "spiderfoot": "http://localhost:5001",
            "flaresolverr": "http://localhost:8191",
            "neo4j": "bolt://localhost:7687",
            "milvus": "localhost:19530",
            "redis": "localhost:6379",
            "postgres": "localhost:5432",
        },
        "llm_instances": {
            "writer": "localhost:8005 (Qwen3-32B GPU)",
            "supervisor": "localhost:8006 (Qwen3-14B CPU)",
            "worker": "localhost:8007 (Qwen3-8B CPU)",
            "vl": "localhost:8008 (Qwen3-VL-8B GPU)",
        },
        "ethical_guardrails": ETHICAL_GUARDRAILS_ENABLED,
    }


# ============================================
# 新增端点：图谱 / 泄露库 / 人脸 / VRAG / Case
# ============================================

class LeakSearchRequest(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    domain: Optional[str] = None


class FaceSearchRequest(BaseModel):
    image_url: str
    threshold: float = 0.85


class VRAGSearchRequest(BaseModel):
    image_url: str
    context: str = ""


class CaseCreateRequest(BaseModel):
    owner: str
    auth_type: str = "self"  # self / due_diligence / journalist
    jurisdiction: str = "CN"
    expires_days: int = 90


@router.get("/graph/{case_id}")
async def get_graph(case_id: str, request: Request):
    """查询 Neo4j 图谱（需认证）"""
    _require_auth(request)
    try:
        from .services.person_resolver import PersonResolver
        from .config import NEO4J_URL, NEO4J_USER, NEO4J_PASS
        resolver = PersonResolver(
            neo4j_url=NEO4J_URL, neo4j_user=NEO4J_USER, neo4j_pass=NEO4J_PASS,
        )
        # 查询 case 相关的 Person 节点和关系
        # _connect_neo4j 是同步方法，用 to_thread 避免阻塞事件循环
        import asyncio
        await asyncio.to_thread(resolver._connect_neo4j)
        if not resolver.neo4j_available or resolver._neo4j_driver is None:
            raise HTTPException(503, "Neo4j 不可用")
        def _query():
            with resolver._neo4j_driver.session() as session:
                result = session.run(
                    "MATCH (p:Person)-[r]->(n) WHERE p.case_id=$case_id "
                    "OR exists((p)<-[:BELONGS_TO]-(:Case {id:$case_id})) "
                    "RETURN p, r, n LIMIT 200",
                    case_id=case_id,
                )
                nodes = []
                edges = []
                for record in result:
                    p = dict(record["p"])
                    n = dict(record["n"])
                    r = dict(record["r"])
                    nodes.append(p)
                    nodes.append(n)
                    edges.append(r)
                return {"nodes": nodes[:100], "edges": edges[:100]}
        result = await asyncio.to_thread(_query)
        return result
    except HTTPException:
        raise
    except Exception as e:
        return {"error": str(e), "nodes": [], "edges": []}


@router.post("/leak/search")
async def leak_search(req: LeakSearchRequest, request: Request):
    """直接查询泄露库（需认证）"""
    _require_auth(request)
    try:
        from .services.leak_lookup import LeakLookupClient
        from .config import DUMP_HUB_URL, LEAKY_URL
        client = LeakLookupClient(DUMP_HUB_URL, LEAKY_URL)
        if req.email:
            return await client.search_email(req.email)
        elif req.username:
            return await client.search_username(req.username)
        elif req.domain:
            return await client.search_domain(req.domain)
        else:
            raise HTTPException(400, "请提供 email/username/domain 之一")
    except HTTPException:
        raise
    except Exception as e:
        return {"error": str(e)}


@router.post("/face/search")
async def face_search(req: FaceSearchRequest, request: Request):
    """人脸搜索（需认证）"""
    _require_auth(request)
    try:
        from .services.compreface_client import CompreFaceClient
        from .config import COMPREFACE_URL, COMPREFACE_API_KEY
        import os
        client = CompreFaceClient(
            base_url=COMPREFACE_URL,
            api_key=os.environ.get("COMPREFACE_API_KEY", COMPREFACE_API_KEY),
        )
        results = await client.search_face(req.image_url, threshold=req.threshold)
        return {"matches": results, "image_url": req.image_url}
    except Exception as e:
        return {"error": str(e), "matches": []}


@router.post("/vrag/search")
async def vrag_search(req: VRAGSearchRequest, request: Request):
    """VRAG 多跳视觉搜索（需认证）"""
    _require_auth(request)
    try:
        from .agents.vrag_agent import VRAGAgent
        vrag = VRAGAgent()
        results = await vrag.dynamic_dag_search(req.image_url, context=req.context)
        return {"hops": results, "image_url": req.image_url}
    except Exception as e:
        return {"error": str(e), "hops": []}


@router.post("/case/create")
async def create_case(req: CaseCreateRequest, request: Request):
    """创建合规 case（需认证）

    在 PostgreSQL cases 表中创建一条新 case，
    设置 owner、auth_type、jurisdiction 和有效期。
    """
    _require_auth(request)
    try:
        import uuid
        import asyncpg

        case_id = str(uuid.uuid4())
        conn = await asyncpg.connect(POSTGRES_DSN)
        try:
            await conn.execute(
                """INSERT INTO cases (id, owner, auth_type, jurisdiction, expires_at)
                   VALUES ($1, $2, $3, $4, NOW() + ($5 || ' days')::INTERVAL)
                   ON CONFLICT DO NOTHING""",
                case_id, req.owner, req.auth_type, req.jurisdiction, str(req.expires_days),
            )
        finally:
            await conn.close()
        return {"case_id": case_id, "expires_days": req.expires_days, "status": "created"}
    except Exception as e:
        # PostgreSQL 不可用时降级
        import uuid
        return {
            "case_id": f"case_{uuid.uuid4().hex[:8]}",
            "warning": f"PostgreSQL 不可用，使用临时 case_id: {e}",
            "expires_days": req.expires_days,
        }
