"""LangGraph FastAPI 路由

端点：
  POST /langgraph/complex-task   — 启动复杂任务（ReAct 代理自主循环）
  POST /langgraph/approve/{tid}  — 恢复被中断的任务（Human-in-the-Loop）
  GET  /langgraph/status/{tid}   — 查询任务状态
  GET  /langgraph/health         — 健康检查
  GET  /langgraph/tools          — 列出所有可用工具

按 CL方案.md 设计，与现有 /chat/* 端点共存：
  - 普通对话 → /chat/action（现有链路）
  - 复杂任务 → /langgraph/complex-task（新增编排层）
"""
import uuid
import time
import asyncio
from typing import Any, Dict, Optional

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
from safety import get_logger

logger = get_logger("langgraph.router")

router = APIRouter()


# ============================================
# 请求/响应模型
# ============================================

class ComplexTaskRequest(BaseModel):
    """复杂任务请求"""
    task: str                          # 任务描述
    thread_id: Optional[str] = None    # 线程 ID（不传则自动生成，用于中断恢复）
    device_id: Optional[str] = None    # 客户端设备 ID（MCP 工具调用用）
    max_steps: int = 50                # 最大循环步数（防死循环）


class ComplexTaskResponse(BaseModel):
    """复杂任务响应"""
    status: str                        # completed / interrupted / error
    thread_id: str                     # 线程 ID
    result: str = ""                   # 最终结果（LLM 回复）
    error: str = ""                    # 错误信息
    duration_ms: float = 0.0
    steps: int = 0                     # 执行步数


class ApprovalRequest(BaseModel):
    """审批请求（恢复中断任务）"""
    decision: str = "approve"          # approve / reject
    feedback: str = ""                 # 用户反馈


class ToolInfo(BaseModel):
    name: str
    description: str = ""
    source: str = ""                   # server / mcp


# ============================================
# 端点实现
# ============================================

@router.get("/health")
async def langgraph_health():
    """LangGraph 编排层健康检查"""
    try:
        from .workflows import get_checkpointer
        from .tool_dispatcher import list_all_tool_names

        checkpointer = get_checkpointer()
        tools = list_all_tool_names()

        return {
            "status": "ok",
            "checkpointer": type(checkpointer).__name__ if checkpointer else "none",
            "available_tools": len(tools),
            "tool_names": tools[:20],  # 只返回前20个避免响应过大
        }
    except Exception as e:
        return {"status": "degraded", "error": str(e)}


@router.get("/tools")
async def list_tools(request: Request):
    """列出所有 LangGraph 可用工具"""
    try:
        from .tool_dispatcher import list_all_tool_names, _get_mcp_tool_schemas, _SERVER_TOOL_SCHEMAS

        tools_info = []
        # 服务器端工具
        for s in _SERVER_TOOL_SCHEMAS:
            f = s["function"]
            tools_info.append(ToolInfo(
                name=f["name"],
                description=f.get("description", "")[:100],
                source="server",
            ))
        # MCP 工具
        for s in _get_mcp_tool_schemas():
            f = s.get("function", {})
            name = f.get("name", "")
            if name and not any(t.name == name for t in tools_info):
                tools_info.append(ToolInfo(
                    name=name,
                    description=f.get("description", "")[:100],
                    source="mcp",
                ))

        logger.info(f"[langgraph/tools] 列出 {len(tools_info)} 个工具")
        return {"status": "ok", "count": len(tools_info), "tools": [t.dict() for t in tools_info]}
    except Exception as e:
        logger.error(f"[langgraph/tools] 列出工具失败: {e}", exc_info=True)
        raise HTTPException(500, f"列出工具失败: {e}")


@router.post("/complex-task")
async def complex_task(req: ComplexTaskRequest, request: Request):
    """启动复杂任务（LangGraph ReAct 代理）

    流程：
      1. 构建 ReAct 代理（LLM + 所有工具 + checkpointer）
      2. 在线程池中调用 graph.invoke 执行任务（同步 checkpointer 兼容）
      3. LLM 自主选择工具、调用、循环直到完成
      4. 若遇到 interrupt() 则返回 interrupted 状态，等待 /approve 恢复

    与 /chat/action 的区别：
      - /chat/action: 单轮对话，LLM → 工具 → 回复（线性）
      - /langgraph/complex-task: 多轮循环，LLM → 工具 → LLM → 工具 → ... → 回复

    注意：使用 graph.invoke（同步）而非 graph.ainvoke（异步），
    因为 SqliteSaver 是同步 checkpointer，不支持异步方法。
    工具调用中的 async 函数会通过 asyncio.run 在子线程中执行。
    """
    start_time = time.time()
    thread_id = req.thread_id or f"task-{uuid.uuid4().hex[:12]}"
    device_id = req.device_id or request.headers.get("X-Device-Id", "default-device")

    logger.info(
        f"[langgraph/complex-task] 启动: thread={thread_id}, device={device_id}, "
        f"task={req.task[:100]!r}"
    )

    try:
        from .workflows import build_complex_task_graph

        # 构建图
        graph = build_complex_task_graph(device_id=device_id)

        # 执行配置
        config = {
            "configurable": {"thread_id": thread_id},
            "recursion_limit": req.max_steps * 2,  # 每步需要2次递归（agent + tool）
        }
        input_messages = {"messages": [{"role": "user", "content": req.task}]}

        # 在线程池中执行 graph.invoke（同步调用，避免 AsyncSqliteSaver 兼容性问题）
        # 工具调度器中的 async 函数会通过 asyncio.run 在子线程中自动执行
        result = await asyncio.to_thread(graph.invoke, input_messages, config=config)

        # 提取最终回复
        messages = result.get("messages", [])
        final_reply = ""
        if messages:
            last_msg = messages[-1]
            if hasattr(last_msg, "content"):
                final_reply = str(last_msg.content)
            else:
                final_reply = str(last_msg)

        duration_ms = round((time.time() - start_time) * 1000, 1)
        logger.info(
            f"[langgraph/complex-task] 完成: thread={thread_id}, "
            f"steps={len(messages)}, duration={duration_ms}ms, "
            f"reply_len={len(final_reply)}"
        )

        return ComplexTaskResponse(
            status="completed",
            thread_id=thread_id,
            result=final_reply,
            duration_ms=duration_ms,
            steps=len(messages),
        ).dict()

    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 1)
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(
            f"[langgraph/complex-task] 失败: thread={thread_id}, "
            f"duration={duration_ms}ms, error={error_msg}",
            exc_info=True,
        )
        return ComplexTaskResponse(
            status="error",
            thread_id=thread_id,
            error=error_msg,
            duration_ms=duration_ms,
        ).dict()


@router.post("/approve/{thread_id}")
async def approve_task(thread_id: str, req: ApprovalRequest, request: Request):
    """恢复被中断的 LangGraph 任务（Human-in-the-Loop）

    当 ReAct 代理遇到 interrupt() 时暂停，用户通过此端点审批后恢复执行。
    """
    start_time = time.time()
    logger.info(
        f"[langgraph/approve] 恢复任务: thread={thread_id}, decision={req.decision}"
    )

    try:
        from .workflows import build_complex_task_graph
        from langgraph.types import Command

        graph = build_complex_task_graph()
        config = {"configurable": {"thread_id": thread_id}}

        # 恢复执行：传入 Command(resume=...) 恢复 interrupt
        resume_value = req.decision if req.decision == "approve" else "reject"
        if req.feedback:
            resume_value = {"decision": req.decision, "feedback": req.feedback}

        # 在线程池中执行（与 complex_task 保持一致，使用同步 graph.invoke）
        result = await asyncio.to_thread(
            graph.invoke,
            Command(resume=resume_value),
            config=config,
        )

        messages = result.get("messages", [])
        final_reply = ""
        if messages:
            last_msg = messages[-1]
            if hasattr(last_msg, "content"):
                final_reply = str(last_msg.content)

        duration_ms = round((time.time() - start_time) * 1000, 1)
        logger.info(
            f"[langgraph/approve] 恢复完成: thread={thread_id}, "
            f"duration={duration_ms}ms, reply_len={len(final_reply)}"
        )

        return ComplexTaskResponse(
            status="completed",
            thread_id=thread_id,
            result=final_reply,
            duration_ms=duration_ms,
            steps=len(messages),
        ).dict()

    except Exception as e:
        duration_ms = round((time.time() - start_time) * 1000, 1)
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(
            f"[langgraph/approve] 恢复失败: thread={thread_id}, error={error_msg}",
            exc_info=True,
        )
        return ComplexTaskResponse(
            status="error",
            thread_id=thread_id,
            error=error_msg,
            duration_ms=duration_ms,
        ).dict()


@router.get("/status/{thread_id}")
async def get_status(thread_id: str, request: Request):
    """查询 LangGraph 任务状态"""
    try:
        from .workflows import get_task_state

        state = await get_task_state(thread_id)
        if state is None:
            return {"status": "not_found", "thread_id": thread_id}

        return {"status": "ok", "state": state}
    except Exception as e:
        logger.error(f"[langgraph/status] 查询失败: {e}", exc_info=True)
        raise HTTPException(500, f"查询状态失败: {e}")
