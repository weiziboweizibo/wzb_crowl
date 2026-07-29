"""MCP WebSocket 回调模块

服务器通过 WebSocket 调用客户端（桌面宠物）的工具。

架构：
    桌面宠物 ──WebSocket──> 服务器端（mcp_proxy）
                              ↑
                         LLM 决定调用工具时
                         通过 WebSocket 把 mcp_call 推给客户端
                         客户端执行后返回 mcp_result

模块组织：
    websocket_manager.py — ConnectionManager（管理 device_id → WebSocket）
    router.py            — FastAPI APIRouter（WS /ws/mcp + HTTP 端点）

集成方式：
    在 main.py 中：
        from mcp_proxy.router import router as mcp_router
        app.include_router(mcp_router, prefix="/mcp")
"""
__version__ = "1.0.0"
