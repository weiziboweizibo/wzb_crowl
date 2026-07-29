"""对话路由模块

提供：
- 对话历史持久化（PostgreSQL，按 device_id 隔离）
- 非流式 / SSE 流式 / 带工具调用的对话端点
- 上下文查看与历史清空端点

device_id 从请求头 X-Device-Id 获取（默认 "default"）。
工具调用走 Phase 3 的 MCP WebSocket 回调，本模块暂留占位。
"""
from .history import (
    save_message,
    get_history,
    clear_history,
    get_context_info,
    build_messages_for_llm,
)
from .router import router

__all__ = [
    "save_message",
    "get_history",
    "clear_history",
    "get_context_info",
    "build_messages_for_llm",
    "router",
]
