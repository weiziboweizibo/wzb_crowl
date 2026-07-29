"""SENTINEL-OSINT MCP (Model Context Protocol) Tool Server

将 OSINT 工具暴露为标准 MCP 工具，供 LLM 通过 tool_calls 调用。

FastAPI 服务（端口 8003）：
    POST /tools/list — 返回所有可用工具的 JSON schema
    POST /tools/call — 接收 {tool_name, arguments}，执行工具并返回结果
    GET  /health     — 健康检查

工具列表：
    search_person   — 综合人员搜索（调用多个工具）
    search_username — 用户名搜索（maigret + sherlock）
    check_email     — 邮箱注册检查（holehe）
    search_domain   — 域名信息（theharvester）
    search_web      — 网页搜索（searxng）
    search_wayback  — 历史快照（wayback）
    leak_lookup     — 泄露库查询（dump-hub + Leaky）
    face_match      — 人脸匹配（CompreFace + Milvus）

所有外部服务不可用时返回错误信息但不抛异常。
"""
import asyncio
import json
import logging
import time
from typing import Any, Dict, List

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

# ============================================
# 外部服务地址
# ============================================
DUMP_HUB_URL = "http://localhost:8001/api/search"
LEAKY_URL = "http://localhost:8002/api/search"
COMPREFACE_URL = "http://localhost:3300"
MILVUS_HOST = "localhost"
MILVUS_PORT = 19530

# 请求超时
HTTP_TIMEOUT = 60.0


# ============================================
# MCP 标准响应构造
# ============================================
def mcp_success(text: str) -> dict:
    """构造 MCP 成功响应"""
    return {
        "content": [{"type": "text", "text": text}],
        "isError": False,
    }


def mcp_error(text: str) -> dict:
    """构造 MCP 错误响应"""
    return {
        "content": [{"type": "text", "text": text}],
        "isError": True,
    }


# ============================================
# 工具定义
# ============================================
TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "name": "search_person",
        "description": "综合人员搜索，调用多个 OSINT 工具（maigret/sherlock/holehe/searxng）并行查询",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "人员标识（用户名/邮箱/真实姓名）"},
                "case_id": {"type": "string", "description": "案件 ID（可选）"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_username",
        "description": "用户名搜索（maigret + sherlock），在数百个社交网站上查找",
        "inputSchema": {
            "type": "object",
            "properties": {
                "username": {"type": "string", "description": "用户名"},
            },
            "required": ["username"],
        },
    },
    {
        "name": "check_email",
        "description": "邮箱注册检查（holehe），查询邮箱在哪些平台注册",
        "inputSchema": {
            "type": "object",
            "properties": {
                "email": {"type": "string", "description": "邮箱地址"},
            },
            "required": ["email"],
        },
    },
    {
        "name": "search_domain",
        "description": "域名信息收集（theharvester），收集邮箱/子域名/IP",
        "inputSchema": {
            "type": "object",
            "properties": {
                "domain": {"type": "string", "description": "域名"},
            },
            "required": ["domain"],
        },
    },
    {
        "name": "search_web",
        "description": "网页搜索（SearXNG 元搜索引擎）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索查询"},
                "categories": {"type": "string", "description": "搜索类别（general/images/news/it）", "default": "general"},
                "max_results": {"type": "integer", "description": "最大结果数", "default": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "search_wayback",
        "description": "Wayback Machine 历史快照查询",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "目标 URL"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "leak_lookup",
        "description": "泄露库查询（dump-hub + Leaky），搜索密码泄露/数据脱库记录",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "查询内容（邮箱/用户名/手机号）"},
                "source": {"type": "string", "description": "指定数据源（dump_hub/leaky/all）", "default": "all"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "face_match",
        "description": "人脸匹配（CompreFace + Milvus），上传图片搜索相似人脸",
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_url": {"type": "string", "description": "图片 URL 或本地路径"},
                "api_key": {"type": "string", "description": "CompreFace API Key"},
            },
            "required": ["image_url"],
        },
    },
]


# ============================================
# 工具执行器
# ============================================
class ToolExecutor:
    """工具执行器：调用各 OSINT 工具并返回结果"""

    def __init__(self):
        # 延迟导入 tool_wrappers 避免循环依赖
        self._tool_registry = None

    def _get_tool_registry(self):
        if self._tool_registry is None:
            try:
                from ..tool_wrappers import TOOL_REGISTRY
                self._tool_registry = TOOL_REGISTRY
            except Exception as e:
                logger.warning(f"无法加载 TOOL_REGISTRY: {e}")
                self._tool_registry = {}
        return self._tool_registry

    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> dict:
        """执行指定工具"""
        start = time.time()
        try:
            handler = getattr(self, f"_tool_{tool_name}", None)
            if handler is None:
                return mcp_error(f"未知工具: {tool_name}")
            result = await handler(arguments)
            duration = int((time.time() - start) * 1000)
            if isinstance(result, dict) and "content" in result:
                return result
            # 包装为 MCP 格式
            return mcp_success(
                json.dumps(result, ensure_ascii=False, default=str)
                if not isinstance(result, str) else result
            )
        except Exception as e:
            logger.exception(f"工具 {tool_name} 执行异常")
            return mcp_error(f"工具执行异常: {e}")

    # --------------------------------------------
    # search_person — 综合人员搜索
    # --------------------------------------------
    async def _tool_search_person(self, args: Dict[str, Any]) -> dict:
        query = args.get("query", "").strip()
        if not query:
            return mcp_error("query 参数不能为空")

        registry = self._get_tool_registry()
        tasks = []
        # 判断查询类型
        if "@" in query:
            # 邮箱：holehe + searxng
            if "holehe" in registry:
                tasks.append(registry["holehe"].run(query))
            if "searxng" in registry:
                tasks.append(registry["searxng"].run(f'"{query}"'))
        else:
            # 用户名：maigret + sherlock + searxng
            if "maigret" in registry:
                tasks.append(registry["maigret"].run(query))
            if "sherlock" in registry:
                tasks.append(registry["sherlock"].run(query))
            if "searxng" in registry:
                tasks.append(registry["searxng"].run(query))

        if not tasks:
            return mcp_error("无可用工具")

        results = await asyncio.gather(*tasks, return_exceptions=True)
        combined = []
        for res in results:
            if isinstance(res, Exception):
                continue
            if isinstance(res, dict):
                combined.append({
                    "tool": res.get("tool", ""),
                    "findings": res.get("findings", []),
                    "error": res.get("error"),
                })
        return {"status": "success", "results": combined}

    # --------------------------------------------
    # search_username — 用户名搜索
    # --------------------------------------------
    async def _tool_search_username(self, args: Dict[str, Any]) -> dict:
        username = args.get("username", "").strip()
        if not username:
            return mcp_error("username 参数不能为空")

        registry = self._get_tool_registry()
        tasks = []
        if "maigret" in registry:
            tasks.append(registry["maigret"].run(username))
        if "sherlock" in registry:
            tasks.append(registry["sherlock"].run(username))
        if not tasks:
            return mcp_error("无可用工具")

        results = await asyncio.gather(*tasks, return_exceptions=True)
        combined = []
        for res in results:
            if isinstance(res, Exception):
                continue
            if isinstance(res, dict):
                combined.append({
                    "tool": res.get("tool", ""),
                    "findings": res.get("findings", []),
                    "error": res.get("error"),
                })
        return {"status": "success", "results": combined}

    # --------------------------------------------
    # check_email — 邮箱注册检查
    # --------------------------------------------
    async def _tool_check_email(self, args: Dict[str, Any]) -> dict:
        email = args.get("email", "").strip()
        if not email:
            return mcp_error("email 参数不能为空")

        registry = self._get_tool_registry()
        if "holehe" not in registry:
            return mcp_error("holehe 工具不可用")

        res = await registry["holehe"].run(email)
        return {
            "tool": res.get("tool", "holehe"),
            "findings": res.get("findings", []),
            "error": res.get("error"),
        }

    # --------------------------------------------
    # search_domain — 域名信息
    # --------------------------------------------
    async def _tool_search_domain(self, args: Dict[str, Any]) -> dict:
        domain = args.get("domain", "").strip()
        if not domain:
            return mcp_error("domain 参数不能为空")

        registry = self._get_tool_registry()
        if "theharvester" not in registry:
            return mcp_error("theharvester 工具不可用")

        res = await registry["theharvester"].run(domain)
        return {
            "tool": res.get("tool", "theharvester"),
            "findings": res.get("findings", []),
            "error": res.get("error"),
        }

    # --------------------------------------------
    # search_web — 网页搜索
    # --------------------------------------------
    async def _tool_search_web(self, args: Dict[str, Any]) -> dict:
        query = args.get("query", "").strip()
        if not query:
            return mcp_error("query 参数不能为空")

        registry = self._get_tool_registry()
        if "searxng" not in registry:
            return mcp_error("searxng 工具不可用")

        categories = args.get("categories", "general")
        max_results = args.get("max_results", 20)
        res = await registry["searxng"].run(
            query, categories=categories, max_results=max_results
        )
        return {
            "tool": res.get("tool", "searxng"),
            "findings": res.get("findings", []),
            "error": res.get("error"),
        }

    # --------------------------------------------
    # search_wayback — 历史快照
    # --------------------------------------------
    async def _tool_search_wayback(self, args: Dict[str, Any]) -> dict:
        url = args.get("url", "").strip()
        if not url:
            return mcp_error("url 参数不能为空")

        registry = self._get_tool_registry()
        if "wayback" not in registry:
            return mcp_error("wayback 工具不可用")

        res = await registry["wayback"].run(url)
        return {
            "tool": res.get("tool", "wayback"),
            "findings": res.get("findings", []),
            "error": res.get("error"),
        }

    # --------------------------------------------
    # leak_lookup — 泄露库查询
    # --------------------------------------------
    async def _tool_leak_lookup(self, args: Dict[str, Any]) -> dict:
        query = args.get("query", "").strip()
        if not query:
            return mcp_error("query 参数不能为空")
        source = args.get("source", "all")

        results = {}
        tasks = []

        if source in ("all", "dump_hub"):
            tasks.append(("dump_hub", self._query_dump_hub(query)))
        if source in ("all", "leaky"):
            tasks.append(("leaky", self._query_leaky(query)))

        if not tasks:
            return mcp_error(f"未知数据源: {source}")

        for name, coro in tasks:
            try:
                results[name] = await coro
            except Exception as e:
                results[name] = {"error": str(e)}

        return {"status": "success", "results": results}

    async def _query_dump_hub(self, query: str) -> dict:
        """查询 dump-hub API"""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(HTTP_TIMEOUT)) as client:
                resp = await client.post(
                    DUMP_HUB_URL,
                    json={"query": query, "limit": 50},
                )
                if resp.status_code != 200:
                    return {"error": f"dump-hub 返回 {resp.status_code}"}
                return resp.json()
        except Exception as e:
            return {"error": f"dump-hub 不可达: {e}"}

    async def _query_leaky(self, query: str) -> dict:
        """查询 Leaky API"""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(HTTP_TIMEOUT)) as client:
                resp = await client.post(
                    LEAKY_URL,
                    json={"query": query, "limit": 50},
                )
                if resp.status_code != 200:
                    return {"error": f"Leaky 返回 {resp.status_code}"}
                return resp.json()
        except Exception as e:
            return {"error": f"Leaky 不可达: {e}"}

    # --------------------------------------------
    # face_match — 人脸匹配
    # --------------------------------------------
    async def _tool_face_match(self, args: Dict[str, Any]) -> dict:
        image_url = args.get("image_url", "").strip()
        if not image_url:
            return mcp_error("image_url 参数不能为空")
        api_key = args.get("api_key", "")

        # 调用 CompreFace 人脸搜索
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
                if image_url.startswith(("http://", "https://")):
                    img_resp = await client.get(image_url)
                    if img_resp.status_code != 200:
                        return mcp_error(f"图片下载失败: {img_resp.status_code}")
                    img_bytes = img_resp.content
                else:
                    from pathlib import Path
                    p = Path(image_url)
                    if not p.exists():
                        return mcp_error(f"图片文件不存在: {image_url}")
                    img_bytes = p.read_bytes()

                headers = {}
                if api_key:
                    headers["x-api-key"] = api_key
                resp = await client.post(
                    f"{COMPREFACE_URL}/api/v1/faces/search",
                    headers=headers,
                    files={"file": ("image.jpg", img_bytes, "image/jpeg")},
                )
                if resp.status_code != 200:
                    return mcp_error(f"CompreFace 返回 {resp.status_code}")
                data = resp.json()
                return {"status": "success", "results": data}
        except Exception as e:
            return mcp_error(f"人脸匹配失败: {e}")


# ============================================
# FastAPI 应用
# ============================================
app = FastAPI(
    title="SENTINEL-OSINT MCP Tool Server",
    description="将 OSINT 工具暴露为标准 MCP 工具，供 LLM 通过 tool_calls 调用",
    version="1.0.0",
)

_executor = ToolExecutor()


@app.post("/tools/list")
async def list_tools(request: Request):
    """返回所有可用工具的 JSON schema"""
    return {"tools": TOOL_DEFINITIONS}


@app.post("/tools/call")
async def call_tool(request: Request):
    """执行工具调用

    请求体: {"tool_name": "search_username", "arguments": {"username": "john"}}
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content=mcp_error("请求体不是有效 JSON"),
        )
    tool_name = body.get("tool_name") or body.get("name")
    arguments = body.get("arguments", {})
    if not tool_name:
        return JSONResponse(
            status_code=400,
            content=mcp_error("缺少 tool_name 参数"),
        )
    result = await _executor.execute(tool_name, arguments)
    return result


@app.get("/health")
async def health():
    """健康检查"""
    # 检查外部服务可用性
    services = {}
    checks = [
        ("dump_hub", f"http://localhost:8001/health"),
        ("leaky", f"http://localhost:8002/health"),
        ("compreface", f"{COMPREFACE_URL}/health"),
    ]
    async with httpx.AsyncClient(timeout=httpx.Timeout(3.0)) as client:
        for name, url in checks:
            try:
                resp = await client.get(url)
                services[name] = resp.status_code == 200
            except Exception:
                services[name] = False

    # 工具注册表
    registry = _executor._get_tool_registry()
    tools_ok = {name: True for name in registry}

    return {
        "status": "ok",
        "service": "sentinel-mcp",
        "timestamp": time.time(),
        "tools_count": len(TOOL_DEFINITIONS),
        "tools": tools_ok,
        "external_services": services,
    }


def run_mcp_server():
    """启动 MCP Tool Server（端口 8003）"""
    import uvicorn
    uvicorn.run(app, host="XXX.XX.XX.XX", port=8003)


if __name__ == "__main__":
    run_mcp_server()
