"""OpenClaw 桥接模块

通过 CLI subprocess 调用 OpenClaw Gateway agent，提供：
- 向 agent 发送消息并获取回复
- 健康检查（HTTP /health）
- 任务结果注入（让 agent 通知用户）

模块组织：
    bridge.py — OpenClawBridge 客户端（异步 subprocess 调用）
    router.py — FastAPI APIRouter（prefix=/openclaw）

集成方式：
    在 main.py 中：
        from openclaw.router import router as openclaw_router
        app.include_router(openclaw_router, prefix="/openclaw")
"""
__version__ = "1.0.0"
