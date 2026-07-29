"""LangGraph 工作流定义

按 CL方案.md 设计：
  - 复杂任务路由到 LangGraph 编排层
  - 支持循环（LLM → 工具 → LLM）、中断恢复（interrupt）、长时运行
  - 使用 AsyncSqliteSaver 持久化状态，进程重启不丢失

工作流类型：
  - complex_task: 通用 ReAct 代理（LLM 自主选择工具、循环执行直到完成）
"""
import os
import sys
import time
import asyncio
from pathlib import Path
from typing import Any, Dict, List, Optional, Annotated
from typing_extensions import TypedDict
import operator

from safety import get_logger

logger = get_logger("langgraph.workflows")

# ============================================
# Checkpointer（AsyncSqliteSaver，持久化到文件）
# ============================================

_CHECKPOINTER_PATH = Path(__file__).resolve().parent.parent / "data" / "langgraph_checkpoints.sqlite"
_checkpointer = None
_checkpointer_lock = None


def get_checkpointer():
    """获取 SqliteSaver 单例（惰性初始化，同步实现）

    使用同步 SqliteSaver：
      - 状态持久化到文件，进程重启不丢失
      - 文件路径基于 __file__ 计算，迁移友好
      - 适合桌面宠物单机场景（无需 PostgreSQL）
      - graph.ainvoke 内部会自动通过 asyncio.to_thread 调用同步方法

    注意：AsyncSqliteSaver.from_conn_string 返回上下文管理器，
    无法直接作为 checkpointer 传给 create_react_agent，
    因此这里使用同步 SqliteSaver，graph.ainvoke 会自动处理。
    """
    global _checkpointer, _checkpointer_lock
    if _checkpointer is not None:
        return _checkpointer

    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
        import sqlite3
        import threading

        _CHECKPOINTER_PATH.parent.mkdir(parents=True, exist_ok=True)
        # SqliteSaver 需要同步 sqlite3 连接
        conn = sqlite3.connect(str(_CHECKPOINTER_PATH), check_same_thread=False)
        _checkpointer = SqliteSaver(conn)
        _checkpointer_lock = threading.Lock()
        logger.info(f"[workflows] SqliteSaver 已初始化: {_CHECKPOINTER_PATH}")
        return _checkpointer
    except Exception as e:
        logger.error(f"[workflows] SqliteSaver 初始化失败，回退到 MemorySaver: {e}")
        try:
            from langgraph.checkpoint.memory import MemorySaver
            _checkpointer = MemorySaver()
            logger.warning("[workflows] 使用 MemorySaver（状态不持久化，重启丢失）")
            return _checkpointer
        except Exception as e2:
            logger.error(f"[workflows] MemorySaver 也失败: {e2}")
            return None


# ============================================
# LLM 模型获取
# ============================================

def get_llm():
    """获取 LangChain ChatOpenAI 模型（指向 LM Studio）

    复用服务器 config 中的 LMSTUDIO_PORT 和 API_KEY。
    """
    try:
        import config as cfg
        from langchain_openai import ChatOpenAI

        port = getattr(cfg, "LMSTUDIO_PORT", 1234)
        api_key = getattr(cfg, "API_KEY", "password")
        default_model = getattr(cfg, "DEFAULT_MODEL", "qwen3.6")

        # LangGraph 复杂任务强制禁用 Qwen3.6 thinking 模式：
        #   1. ReAct 代理需要 LLM 直接产出 tool_calls 或最终回复
        #   2. thinking 会消耗大量 max_tokens，导致 content 为空
        #   3. 多轮工具调用中 thinking 会显著增加延迟
        # 通过 chat_template_kwargs.enable_thinking=False 禁用（llama-server 标准方式）
        # 同时增大 max_tokens 作为兜底（即使 LM Studio 未生效，也有足够空间生成 content）
        extra_body = {"chat_template_kwargs": {"enable_thinking": False}}

        # max_tokens 设为 8192：即使 thinking 未被完全禁用，也有足够空间生成 content
        # （thinking 通常消耗 500-2000 tokens，8192 足够覆盖工具调用 + 最终回复）
        max_tokens = 8192

        llm = ChatOpenAI(
            model=default_model,
            base_url=f"http://XXX.XX.XX.XX:{port}/v1",
            api_key=api_key,
            temperature=0.7,
            max_tokens=max_tokens,
            extra_body=extra_body,
            timeout=300,  # 5 分钟超时，防止长任务卡死
        )
        logger.info(f"[workflows] LLM 已创建: model={default_model}, port={port}")
        return llm
    except Exception as e:
        logger.error(f"[workflows] LLM 创建失败: {e}", exc_info=True)
        raise


# ============================================
# 系统提示词获取
# ============================================

def get_system_prompt() -> str:
    """获取当前系统提示词（IDENTITY + NOTES + skill 列表）"""
    try:
        from prompts.system_prompt import get_system_prompt as _get
        return _get()
    except Exception as e:
        logger.warning(f"[workflows] 加载系统提示词失败，使用兜底: {e}")
        return "你是 Crowl AI 系统的主 Agent，负责帮助用户完成复杂任务。"


# ============================================
# 复杂任务工作流（ReAct 代理）
# ============================================

def build_complex_task_graph(device_id: Optional[str] = None):
    """构建复杂任务 ReAct 代理图

    使用 langgraph.prebuilt.create_react_agent：
      - LLM 自主选择工具并调用
      - 工具结果反馈给 LLM
      - 循环直到 LLM 产出最终回复
      - 支持 checkpointer 持久化
      - 支持 interrupt() 中断恢复

    Args:
        device_id: 客户端设备 ID（用于 MCP 工具调用）

    Returns:
        编译后的 LangGraph 可执行图
    """
    from langgraph.prebuilt import create_react_agent
    from .tool_dispatcher import get_all_langchain_tools, _get_default_device_id

    # 设备 ID getter
    if device_id:
        device_id_getter = lambda: device_id
    else:
        device_id_getter = _get_default_device_id

    # 获取所有工具
    tools = get_all_langchain_tools(device_id_getter)
    logger.info(f"[workflows] 构建复杂任务图: {len(tools)} 个工具, device={device_id_getter()}")

    # 获取 LLM
    llm = get_llm()

    # 系统提示词
    system_prompt = get_system_prompt()

    # 构建 ReAct 代理
    checkpointer = get_checkpointer()
    graph = create_react_agent(
        llm,
        tools,
        prompt=system_prompt,
        checkpointer=checkpointer,
    )
    logger.info("[workflows] 复杂任务 ReAct 图已构建")
    return graph


# ============================================
# 任务状态查询
# ============================================

async def get_task_state(thread_id: str) -> Optional[Dict[str, Any]]:
    """查询指定线程的任务状态

    Args:
        thread_id: 线程 ID

    Returns:
        任务状态字典，包含 messages 列表和当前状态
    """
    try:
        checkpointer = get_checkpointer()
        if checkpointer is None:
            return None

        config = {"configurable": {"thread_id": thread_id}}
        # 在线程池中执行同步 get 调用（避免阻塞事件循环）
        checkpoint_tuple = await asyncio.to_thread(checkpointer.get, config)
        if checkpoint_tuple is None:
            return None

        # LangGraph 1.2.x: checkpoint_tuple 可能是 namedtuple 或 dict
        # 兼容两种访问方式
        if hasattr(checkpoint_tuple, "channel_values"):
            state = checkpoint_tuple.channel_values
        elif isinstance(checkpoint_tuple, dict):
            state = checkpoint_tuple.get("channel_values", {})
        else:
            state = {}

        if hasattr(checkpoint_tuple, "next"):
            next_step = checkpoint_tuple.next
        elif isinstance(checkpoint_tuple, dict):
            next_step = checkpoint_tuple.get("next", [])
        else:
            next_step = []

        messages = state.get("messages", []) if isinstance(state, dict) else []

        # 提取消息摘要
        msg_summary = []
        for msg in messages:
            msg_type = type(msg).__name__
            content = ""
            if hasattr(msg, "content"):
                content = str(msg.content)[:200]
            msg_summary.append({"type": msg_type, "content_preview": content})

        return {
            "thread_id": thread_id,
            "message_count": len(messages),
            "messages": msg_summary,
            "next": next_step,
        }
    except Exception as e:
        logger.error(f"[workflows] 查询任务状态失败: {e}", exc_info=True)
        return None
