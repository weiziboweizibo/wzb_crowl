"""dump-hub 泄露库查询服务（原生 Python 替代 Docker 容器）

替代 ghcr.io/dump-hub/dump-hub:latest 镜像，查询 Elasticsearch 中的泄露数据。
端口：8001

端点：
    POST /search         查询泄露数据（支持 email/username/domain）
    POST /api/search     兼容 leak_lookup.py 客户端（body: {"query": {...}, "size": N}）
    GET  /api/stats      泄露库统计信息
    GET  /health         健康检查

外部依赖不可用时优雅降级，返回空结果。
可独立运行：python3 dump_hub_mock.py
"""
import os
import logging
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, Request
from pydantic import BaseModel, Field

# ============================================
# 日志配置
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("dump_hub")

# ============================================
# 配置（环境变量可覆盖，避免硬编码绝对路径）
# ============================================
ES_URL = os.getenv("ELASTICSEARCH_URL", "http://localhost:9200").rstrip("/")
ES_INDEX = os.getenv("DUMP_HUB_INDEX", "leaks")
SERVICE_HOST = os.getenv("DUMP_HUB_HOST", "XXX.XX.XX.XX")
SERVICE_PORT = int(os.getenv("DUMP_HUB_PORT", "8001"))

# ES 请求超时
_ES_TIMEOUT = httpx.Timeout(10.0)

app = FastAPI(title="dump-hub Mock Service", version="1.0.0")


# ============================================
# 请求模型
# ============================================
class SearchRequest(BaseModel):
    """泄露查询请求

    支持两种调用形式：
    1. 直接传 email/username/domain：{"email": "a@b.com"}
    2. 兼容 leak_lookup.py 客户端：{"query": {"email": "a@b.com"}, "size": 100}
    """

    email: Optional[str] = None
    username: Optional[str] = None
    domain: Optional[str] = None
    query: Optional[Dict[str, Any]] = None
    size: int = Field(default=100, ge=1, le=10000)


# ============================================
# 内部方法：查询 Elasticsearch
# ============================================
async def _query_elasticsearch(
    email: Optional[str],
    username: Optional[str],
    domain: Optional[str],
    size: int,
) -> List[Dict[str, Any]]:
    """构建并执行 ES 查询，返回命中记录列表

    任一环节失败均返回空列表，不抛异常。
    """
    # 构建 bool should 查询
    should_clauses: List[Dict[str, Any]] = []
    if email:
        should_clauses.append({"term": {"email.keyword": {"value": email}}})
        # 兜底：未分词字段
        should_clauses.append({"term": {"email": {"value": email}}})
    if username:
        should_clauses.append({"term": {"username.keyword": {"value": username}}})
        should_clauses.append({"term": {"username": {"value": username}}})
    if domain:
        # 域名查询：匹配以该域名结尾的邮箱
        should_clauses.append(
            {"wildcard": {"email.keyword": {"value": f"*@{domain}"}}}
        )
        should_clauses.append({"term": {"domain.keyword": {"value": domain}}})

    if not should_clauses:
        return []

    es_query: Dict[str, Any] = {
        "query": {"bool": {"should": should_clauses, "minimum_should_match": 1}},
        "size": size,
    }

    try:
        async with httpx.AsyncClient(timeout=_ES_TIMEOUT) as client:
            resp = await client.post(
                f"{ES_URL}/{ES_INDEX}/_search",
                json=es_query,
                headers={"Content-Type": "application/json"},
            )
            if resp.status_code != 200:
                logger.warning("ES 查询返回 %s: %s", resp.status_code, resp.text[:200])
                return []
            data = resp.json()
            hits = data.get("hits", {}).get("hits", [])
            results: List[Dict[str, Any]] = []
            for hit in hits:
                source = hit.get("_source", {})
                # 标注来源索引与文档 ID
                source.setdefault("_id", hit.get("_id", ""))
                source.setdefault("_index", hit.get("_index", ES_INDEX))
                results.append(source)
            return results
    except Exception as e:
        logger.warning("Elasticsearch 查询失败（降级返回空结果）: %s", e)
        return []


async def _get_es_stats() -> Dict[str, Any]:
    """获取 ES 统计信息，失败返回空统计"""
    try:
        async with httpx.AsyncClient(timeout=_ES_TIMEOUT) as client:
            resp = await client.get(f"{ES_URL}/{ES_INDEX}/_count")
            if resp.status_code != 200:
                return {"total": 0, "by_breach": {}}
            data = resp.json()
            return {"total": data.get("count", 0), "by_breach": {}}
    except Exception as e:
        logger.warning("ES 统计查询失败: %s", e)
        return {"total": 0, "by_breach": {}}


def _extract_params(body: SearchRequest):
    """从请求体提取 email/username/domain/size（兼容 query 嵌套）"""
    email = body.email
    username = body.username
    domain = body.domain
    size = body.size

    # 兼容 leak_lookup.py 客户端的 {"query": {...}, "size": N}
    if body.query:
        email = email or body.query.get("email")
        username = username or body.query.get("username")
        domain = domain or body.query.get("domain")

    return email, username, domain, size


# ============================================
# API 端点
# ============================================
@app.post("/search")
async def search(req: SearchRequest):
    """查询泄露数据（主端点）

    返回 {"results": [...], "count": N}
    ES 不可用时返回空结果。
    """
    email, username, domain, size = _extract_params(req)
    results = await _query_elasticsearch(email, username, domain, size)
    return {"results": results, "count": len(results)}


@app.post("/api/search")
async def api_search(req: SearchRequest):
    """兼容 leak_lookup.py 客户端的查询端点

    客户端调用形式：POST /api/search {"query": {"email": "..."}, "size": 100}
    返回字段兼容 results/hits/items。
    """
    email, username, domain, size = _extract_params(req)
    results = await _query_elasticsearch(email, username, domain, size)
    # 同时提供 results/hits/items 字段，兼容客户端多字段回退解析
    return {"results": results, "hits": results, "items": results, "count": len(results)}


@app.get("/api/stats")
async def api_stats():
    """泄露库统计信息"""
    stats = await _get_es_stats()
    return stats


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok", "service": "dump_hub", "es_url": ES_URL}


@app.get("/")
async def root():
    """根路径信息"""
    return {
        "service": "dump-hub Mock",
        "endpoints": ["/search", "/api/search", "/api/stats", "/health"],
    }


# ============================================
# 独立运行入口
# ============================================
if __name__ == "__main__":
    import uvicorn

    logger.info("启动 dump-hub Mock 服务: %s:%d (ES=%s)", SERVICE_HOST, SERVICE_PORT, ES_URL)
    uvicorn.run(app, host=SERVICE_HOST, port=SERVICE_PORT, log_level="info")
