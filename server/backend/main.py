"""桌面宠物 AI 服务器端主服务

部署在远程服务器（XXX.XX.XX.XX），提供：
- LLM 推理（OpenAI 兼容 API，代理到 LM Studio）
- 对话历史持久化（PostgreSQL）
- 记忆系统（ChromaDB + bge-m3）
- 网络搜索（SearXNG）
- STT/TTS
- OpenClaw 桥接
- SENTINEL-OSINT
- MCP WebSocket 回调（调用客户端工具）
- API Key 认证

启动：
    cd /root/pet_ai_backend
    python main.py
"""
import os
import sys
import json
import time
import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import httpx

# 确保能 import config 和其他模块
sys.path.insert(0, str(Path(__file__).parent))

import config as cfg
from safety import get_logger, setup_logging
from safety.degradation import degradation_manager
from auth.api_key import APIKeyMiddleware

# 初始化日志（setup_logging 由 safety.logger 提供）
setup_logging(cfg.LOG_LEVEL)
logger = get_logger("main")

# 导入模型管理器
from model_manager import model_manager


# ============================================
# 请求/响应模型
# ============================================
class LoadModelRequest(BaseModel):
    model: str


# ============================================
# FastAPI 应用
# ============================================
app = FastAPI(
    title="桌面宠物 AI 服务器端",
    description="LLM 推理 + 对话历史 + 记忆 + 搜索 + STT/TTS + OpenClaw + SENTINEL",
    version="2.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API Key 认证中间件（统一校验 X-API-Key / Bearer Token）
app.add_middleware(APIKeyMiddleware)


# ============================================
# 启动和关闭事件
# ============================================
@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("[STARTUP] 桌面宠物 AI 服务器端启动中...")
    logger.info(f"[STARTUP] 主进程 PID: {os.getpid()}")
    logger.info(f"[STARTUP] 配置: HOST={cfg.HOST}, PORT={cfg.BACKEND_PORT}")
    logger.info(f"[STARTUP] 数据库: {cfg.DATABASE_URL}")
    logger.info(f"[STARTUP] LM Studio: http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}")
    logger.info(f"[STARTUP] SearXNG: {cfg.SEARXNG_URL}")
    logger.info("=" * 60)

    # 初始化数据库
    try:
        from storage.postgres import init_db
        init_db()
        logger.info("[STARTUP] 数据库初始化完成")
    except Exception as e:
        logger.error(f"[STARTUP] 数据库初始化失败: {e}")
        logger.warning("[STARTUP] 数据库不可用，降级运行（对话历史不持久化）")

    # 加载默认模型
    try:
        await _load_default_model()
    except Exception as e:
        logger.error(f"[STARTUP] 默认模型加载失败: {e}")

    # 启动后台进程清理任务，防止 llama-server 堆积
    try:
        asyncio.create_task(_periodic_process_cleanup())
        logger.info("[STARTUP] 进程清理后台任务已启动")
    except Exception as e:
        logger.warning(f"[STARTUP] 进程清理后台任务启动失败: {e}")

    # 启动任务调度器（定时任务编排）
    try:
        from tasks.scheduler import start_task_scheduler
        asyncio.create_task(start_task_scheduler(app))
        logger.info("[STARTUP] 任务调度器后台任务已启动")
    except Exception as e:
        logger.warning(f"[STARTUP] 任务调度器后台任务启动失败: {e}")

    # 保存主事件循环引用，供同步上下文中的工具调用使用
    loop = asyncio.get_event_loop()
    app.state.loop = loop
    try:
        from chat.router import set_event_loop
        set_event_loop(loop)
    except Exception as e:
        logger.warning(f"[STARTUP] 注入 chat.router 事件循环失败: {e}")
    logger.info("[STARTUP] 服务器端启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("[SHUTDOWN] 服务器端关闭中...")
    # 停止后台清理任务
    app.state.stop_cleanup = True
    # 停止任务调度器
    app.state.stop_task_scheduler = True
    # 卸载模型并清理 llama-server 进程
    try:
        logger.info("[SHUTDOWN] 卸载 LM Studio 模型并清理子进程...")
        result = await asyncio.to_thread(model_manager.unload_model)
        logger.info(f"[SHUTDOWN] 模型卸载结果: {result}")
    except Exception as e:
        logger.error(f"[SHUTDOWN] 卸载模型失败: {e}")
    try:
        from storage.postgres import close_pool
        close_pool()
    except Exception as e:
        logger.error(f"[SHUTDOWN] 关闭数据库连接池失败: {e}")
    logger.info("[SHUTDOWN] 服务器端已关闭")


async def _periodic_process_cleanup():
    """后台任务：定期检查并限制 llama-server 数量，防止进程/显存泄漏"""
    app.state.stop_cleanup = False
    max_count = getattr(cfg, "LLAMA_SERVER_MAX_COUNT", 2)
    logger.info(f"[PROCESS_CLEANUP] 后台进程清理任务已启动，max_llama_servers={max_count}")
    while not getattr(app.state, "stop_cleanup", False):
        try:
            await asyncio.to_thread(model_manager.periodic_cleanup, max_llama_servers=max_count)
            logger.info("[PROCESS_CLEANUP] 定期进程清理执行完成")
        except Exception as e:
            logger.warning(f"[PROCESS_CLEANUP] 清理异常: {e}")
        # 每 60 秒检查一次
        for _ in range(60):
            if getattr(app.state, "stop_cleanup", False):
                break
            await asyncio.sleep(1)
    logger.info("[PROCESS_CLEANUP] 后台进程清理任务已停止")


async def _load_default_model():
    """加载默认模型（后台线程执行，避免阻塞事件循环）"""
    if not cfg.DEFAULT_MODEL:
        logger.warning("[STARTUP] 未配置默认模型，跳过自动加载")
        return
    logger.info(f"[STARTUP] 加载默认模型: {cfg.DEFAULT_MODEL}")
    mcfg = cfg.get_model_config(cfg.DEFAULT_MODEL)
    if not mcfg:
        logger.warning(f"[STARTUP] 默认模型配置不存在: {cfg.DEFAULT_MODEL}")
        return
    if not Path(mcfg["model_path"]).exists():
        logger.warning(f"[STARTUP] 默认模型文件不存在，跳过自动加载: {mcfg['model_path']}")
        return
    try:
        result = await asyncio.to_thread(model_manager.load_model, cfg.DEFAULT_MODEL)
        if result.get("success"):
            logger.info(f"[STARTUP] 模型加载成功: {cfg.DEFAULT_MODEL}")
        else:
            logger.error(f"[STARTUP] 模型加载失败: {result.get('error')}")
    except Exception as e:
        logger.error(f"[STARTUP] 模型加载异常: {e}")


# ============================================
# 健康检查（公开端点，不需要 API Key）
# ============================================
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": "2.0.0",
        "timestamp": int(time.time()),
        "degradation": degradation_manager.get_status().get("level", "NORMAL"),
    }


# ============================================
# 管理端点（保留现有，认证由中间件统一处理）
# ============================================
@app.get("/admin/status")
async def admin_status(request: Request):
    """后端状态"""
    return model_manager.get_status()


@app.get("/admin/models")
async def admin_models(request: Request):
    """可用模型列表"""
    return {"models": cfg.list_models()}


@app.post("/admin/load")
async def admin_load_model(req: LoadModelRequest, request: Request):
    """加载指定模型（先卸载当前的）"""
    result = await asyncio.to_thread(model_manager.load_model, req.model)
    if not result.get("success"):
        raise HTTPException(500, result.get("error", "加载失败"))
    return result


@app.post("/admin/unload")
async def admin_unload_model(request: Request):
    """卸载当前模型"""
    return await asyncio.to_thread(model_manager.unload_model)


@app.get("/admin/logs")
async def admin_logs(request: Request, lines: int = 50):
    """获取最近日志"""
    return {"logs": model_manager.get_logs(lines)}


# ============================================
# OpenAI 兼容 API（保留现有，代理到 LM Studio）
# ============================================
@app.get("/v1/models")
async def list_models(request: Request):
    """返回当前加载的模型"""
    if not model_manager.is_running:
        return {"object": "list", "data": []}
    mcfg = cfg.get_model_config(model_manager.current_model)
    if not mcfg:
        return {"object": "list", "data": []}
    return {
        "object": "list",
        "data": [{
            "id": mcfg["served_name"],
            "object": "model",
            "created": int(time.time()),
            "owned_by": "pet-ai",
            "context_window": mcfg.get("context_length", mcfg.get("max_model_len", 32768)),
            "max_model_len": mcfg.get("max_model_len", 32768),
        }]
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    """代理 chat completions 到 LM Studio"""
    if not model_manager.is_running:
        raise HTTPException(503, "没有模型已加载，请先加载模型")

    body = await request.json()
    is_stream = body.get("stream", False)

    # 转发到 LM Studio
    lmstudio_url = f"http://localhost:{cfg.LMSTUDIO_PORT}/v1/chat/completions"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {cfg.API_KEY}"}

    if is_stream:
        async def stream_proxy():
            async with httpx.AsyncClient(timeout=httpx.Timeout(300.0)) as client:
                async with client.stream("POST", lmstudio_url, json=body, headers=headers) as resp:
                    # 必须保留 SSE 事件边界（空行），否则 OpenAI 客户端无法解析流
                    async for line in resp.aiter_lines():
                        if line:
                            yield f"{line}\n\n"
        return StreamingResponse(stream_proxy(), media_type="text/event-stream")
    else:
        async with httpx.AsyncClient(timeout=httpx.Timeout(300.0)) as client:
            resp = await client.post(lmstudio_url, json=body, headers=headers)
            return JSONResponse(content=resp.json(), status_code=resp.status_code)


@app.api_route("/v1/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_v1(path: str, request: Request):
    """代理其他 v1 路径到 LM Studio（如 /v1/messages、/v1/embeddings 等）

    支持 SSE 流式响应透传，满足 Anthropic SDK 流式请求。
    """
    if not model_manager.is_running:
        logger.warning(f"[/v1/{path}] 拒绝请求: 没有模型已加载")
        raise HTTPException(503, "没有模型已加载")

    lmstudio_url = f"http://localhost:{cfg.LMSTUDIO_PORT}/v1/{path}"
    headers = dict(request.headers)
    headers["Authorization"] = f"Bearer {cfg.API_KEY}"
    headers.pop("host", None)

    body = await request.body()

    # 判断是否为流式请求：请求体包含 stream=true 或 Accept 头包含 text/event-stream
    is_stream = False
    if body:
        try:
            body_json = json.loads(body)
            is_stream = body_json.get("stream", False) is True
        except Exception:
            pass
    if not is_stream:
        accept = headers.get("accept", "")
        is_stream = "text/event-stream" in accept.lower()

    logger.info(f"[/v1/{path}] 代理到 LM Studio: {lmstudio_url}, stream={is_stream}")

    async with httpx.AsyncClient(timeout=httpx.Timeout(300.0)) as client:
        method = request.method
        if is_stream:
            async def stream_proxy():
                async with client.stream(method, lmstudio_url, content=body, headers=headers) as resp:
                    async for chunk in resp.aiter_bytes():
                        if chunk:
                            yield chunk
            return StreamingResponse(
                stream_proxy(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "X-Accel-Buffering": "no",
                },
            )
        else:
            resp = await client.request(method, lmstudio_url, content=body, headers=headers)
            content_type = resp.headers.get("content-type", "application/json")
            if "application/json" in content_type:
                return JSONResponse(content=resp.json(), status_code=resp.status_code)
            return Response(content=resp.content, status_code=resp.status_code, media_type=content_type)


# ============================================
# 路由挂载（Phase 2 会实现具体功能，此处先创建占位）
# ============================================
mounted_routers = []

# 对话路由
try:
    from chat.router import router as chat_router
    app.include_router(chat_router, prefix="/chat", tags=["chat"])
    mounted_routers.append("chat")
except Exception as e:
    logger.warning(f"chat 路由挂载失败: {e}")

# 认证路由
try:
    from auth.router import router as auth_router
    app.include_router(auth_router, prefix="/api", tags=["auth"])
    mounted_routers.append("auth")
    logger.info("[STARTUP] auth 路由已挂载到 /api/auth/*")
except Exception as e:
    logger.warning(f"auth 路由挂载失败: {e}")

# 记忆系统路由（替代原 main.py 中的内联 /memory/* 端点）
try:
    from memory.router import router as memory_router
    app.include_router(memory_router, prefix="/memory", tags=["memory"])
    mounted_routers.append("memory")
    logger.info("[STARTUP] memory 路由已挂载到 /memory/*")
except Exception as e:
    logger.warning(f"memory 路由挂载失败: {e}")

# 搜索路由
try:
    from search.router import router as search_router
    app.include_router(search_router, prefix="/search", tags=["search"])
    mounted_routers.append("search")
except Exception as e:
    logger.warning(f"search 路由挂载失败: {e}")

# STT 路由
try:
    from stt.router import router as stt_router
    app.include_router(stt_router, prefix="/stt", tags=["stt"])
    mounted_routers.append("stt")
except Exception as e:
    logger.warning(f"stt 路由挂载失败: {e}")

# TTS 路由
try:
    from tts.router import router as tts_router
    app.include_router(tts_router, prefix="/tts", tags=["tts"])
    mounted_routers.append("tts")
except Exception as e:
    logger.warning(f"tts 路由挂载失败: {e}")

# OpenClaw 路由
try:
    from openclaw.router import router as openclaw_router
    app.include_router(openclaw_router, prefix="/openclaw", tags=["openclaw"])
    mounted_routers.append("openclaw")
    logger.info("[STARTUP] openclaw 路由已挂载到 /openclaw/*")
except Exception as e:
    logger.warning(f"openclaw 路由挂载失败: {e}")

# MCP 代理路由（含 WebSocket /ws/mcp）
# 注意：mcp_proxy 路由不使用 prefix，因为 WebSocket 端点 /ws/mcp 需要以 /ws/ 开头
# 以便 APIKeyMiddleware 通过 query 参数认证
try:
    from mcp_proxy.router import router as mcp_router, MCP_TOOL_SCHEMAS
    app.include_router(mcp_router, tags=["mcp"])
    app.state.tools = MCP_TOOL_SCHEMAS
    mounted_routers.append("mcp")
    logger.info(
        f"[STARTUP] mcp_proxy 路由已挂载（WS /ws/mcp, GET /mcp/tools, POST /mcp/call/*）, "
        f"工具数={len(MCP_TOOL_SCHEMAS)}"
    )
except Exception as e:
    logger.warning(f"mcp 路由挂载失败: {e}")

# 混合工具路由（客户端负责 IO，服务器负责 GPU 推理）
# 端点：POST /hybrid/ui_tars_infer（UI-TARS 推理）、POST /hybrid/parse_document（文档解析）
try:
    from hybrid.router import router as hybrid_router
    app.include_router(hybrid_router)
    mounted_routers.append("hybrid")
    logger.info(
        "[STARTUP] hybrid 路由已挂载（POST /hybrid/ui_tars_infer, POST /hybrid/parse_document）"
    )
except Exception as e:
    logger.warning(f"hybrid 路由挂载失败: {e}")

# 监控路由
try:
    from monitoring.router import router as monitor_router
    app.include_router(monitor_router, prefix="/monitor", tags=["monitor"])
    mounted_routers.append("monitor")
except Exception as e:
    logger.warning(f"monitor 路由挂载失败: {e}")

# 任务编排路由（定时任务/待办任务）
try:
    from tasks.router import router as tasks_router
    app.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
    mounted_routers.append("tasks")
    logger.info("[STARTUP] tasks 路由已挂载到 /tasks/*")
except Exception as e:
    logger.warning(f"tasks 路由挂载失败: {e}")

# 提示词管理路由（客户端同步 skill 文件到服务器）
try:
    from prompts.router import router as prompts_router
    app.include_router(prompts_router, prefix="/prompts", tags=["prompts"])
    mounted_routers.append("prompts")
    logger.info("[STARTUP] prompts 路由已挂载到 /prompts/*（含 /prompts/skills/sync）")
except Exception as e:
    logger.warning(f"prompts 路由挂载失败: {e}")

# Metrics 路由（Token 速度等）
try:
    from metrics.router import router as metrics_router
    app.include_router(metrics_router, prefix="/metrics", tags=["metrics"])
    mounted_routers.append("metrics")
    logger.info("[STARTUP] metrics 路由已挂载到 /metrics/*")
except Exception as e:
    logger.warning(f"metrics 路由挂载失败: {e}")

# 网盘路由（Cloud Drive：上传 zstd-15 → 服务端解压 → zstd-22 重新压缩存储；下载直接传输 zstd-22 文件）
try:
    from cloud_drive.router import router as cloud_drive_router
    app.include_router(cloud_drive_router, prefix="/cloud_drive", tags=["cloud_drive"])
    mounted_routers.append("cloud_drive")
    logger.info("[STARTUP] cloud_drive 路由已挂载到 /cloud_drive/*")
except Exception as e:
    logger.warning(f"cloud_drive 路由挂载失败: {e}")

# SENTINEL-OSINT 情报检索系统（保留现有逻辑，懒加载，失败时降级）
try:
    from sentinel.router import router as sentinel_router
    app.include_router(sentinel_router)
    mounted_routers.append("sentinel")
    logger.info("[STARTUP] SENTINEL-OSINT 路由已挂载到 /sentinel/*")

    # 挂载合规中间件（Ethical Guardrails）
    try:
        from sentinel.config import ETHICAL_GUARDRAILS_ENABLED
        if ETHICAL_GUARDRAILS_ENABLED:
            from sentinel.middleware.ethical_guardrails import EthicalGuardrailMiddleware
            app.add_middleware(EthicalGuardrailMiddleware)
            logger.info("[STARTUP] SENTINEL-OSINT 合规中间件已挂载")
    except Exception as e:
        logger.warning(f"[STARTUP] SENTINEL-OSINT 合规中间件加载失败（非致命）: {e}")

    # 挂载 MCP Tool Server（端口 8003，独立进程）
    try:
        from sentinel.services.mcp_server import run_mcp_server
        import threading
        def _start_mcp():
            try:
                run_mcp_server()
            except Exception as e:
                logger.error(f"[STARTUP] SENTINEL-OSINT MCP Tool Server 运行失败: {e}")
        t = threading.Thread(target=_start_mcp, daemon=True)
        t.start()
        logger.info("[STARTUP] SENTINEL-OSINT MCP Tool Server 已启动（端口 8003）")
    except Exception as e:
        logger.warning(f"[STARTUP] SENTINEL-OSINT MCP Tool Server 启动失败（非致命）: {e}")

except Exception as e:
    logger.warning(f"[STARTUP] SENTINEL-OSINT 加载失败（非致命）: {e}")

# LangGraph 编排层路由（复杂任务工作流）
try:
    from langgraph_integration.router import router as langgraph_router
    app.include_router(langgraph_router, prefix="/langgraph", tags=["langgraph"])
    mounted_routers.append("langgraph")
    logger.info("[STARTUP] langgraph 路由已挂载到 /langgraph/*")
except Exception as e:
    logger.warning(f"[STARTUP] langgraph 路由挂载失败（非致命）: {e}")

try:
    from visualization.router import router as visualization_router
    app.include_router(visualization_router, tags=["visualization"])
    mounted_routers.append("visualization")
    logger.info("[STARTUP] visualization 路由已挂载到 /visualization/*")
except Exception as e:
    logger.warning(f"[STARTUP] visualization 路由挂载失败（非致命）: {e}")

logger.info(f"[STARTUP] 路由挂载完成: {mounted_routers}")


# ============================================
# 启动入口
# ============================================
if __name__ == "__main__":
    import uvicorn
    # 统一后端运行在 BACKEND_PORT 端口，LM Studio 在 LMSTUDIO_PORT 端口
    # 统一后端代理 LM Studio 的请求
    uvicorn.run(
        app,
        host=cfg.HOST,
        port=cfg.BACKEND_PORT,
        log_level="info",
    )
