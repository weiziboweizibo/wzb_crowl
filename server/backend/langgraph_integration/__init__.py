"""LangGraph 编排层（服务器端）

按 CL方案.md 设计：
  - 普通对话继续走 Crowl 现有 FastAPI + chat/router 链路
  - 复杂任务路由到 LangGraph 编排层（循环、中断恢复、长时运行）
  - 通过现有 MCP WebSocket 机制调用客户端工具，工具层零重复开发

模块结构：
  - tool_dispatcher.py: 统一工具调度（服务器端工具 + 客户端 MCP 工具）
  - workflows.py: StateGraph 工作流定义
  - router.py: FastAPI APIRouter（/langgraph/* 端点）
"""
