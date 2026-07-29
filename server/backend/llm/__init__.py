"""LLM 推理模块

提供基于 LM Studio（OpenAI 兼容 API）的对话能力：
- 非流式对话
- SSE 流式对话（思考 / 回复分离）
- 带工具调用的对话循环（用于 MCP 回调）

设计为无状态客户端：服务器端多设备共享一个客户端实例，
对话历史由 chat.history 模块按 device_id 持久化到 PostgreSQL。
"""
from .client import LMStudioClient
from .stream_parser import StreamThinkParser, parse_thinking_content

__all__ = ["LMStudioClient", "StreamThinkParser", "parse_thinking_content"]
