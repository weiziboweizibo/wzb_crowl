"""子 Agent 模块

提供 sub_agent 工具：在服务器端启动一个子 Agent，子 Agent 可以调用所有工具
（包括 sub_agent 自身，支持递归），与主 Agent 共享长期记忆系统。

子 Agent 基于 langgraph-main 的 ReAct 模式，但使用自有的工具调用循环
（llm.client.LMStudioClient.chat_with_tools_iter），与主 Agent 保持一致。
"""
from .runner import (
    SUB_AGENT_TOOL_SCHEMA,
    list_available_models,
    run_sub_agent,
    sync_run_sub_agent,
)

__all__ = [
    "SUB_AGENT_TOOL_SCHEMA",
    "list_available_models",
    "run_sub_agent",
    "sync_run_sub_agent",
]
