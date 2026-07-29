"""OpenClaw 桥接 FastAPI 路由

端点：
    POST /openclaw/event   — 接收 OpenClaw 事件
    GET  /openclaw/status  — OpenClaw 状态
    POST /openclaw/chat    — OpenClaw 对话

认证由主应用的 APIKeyMiddleware 统一处理（除 /status 外）。
"""
from typing import Optional
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from safety import get_logger
from openclaw.bridge import get_bridge

logger = get_logger("openclaw.router")

router = APIRouter()


# ============================================
# 请求模型
# ============================================
class OpenClawEventRequest(BaseModel):
    """OpenClaw 事件请求"""
    event_type: str               # 事件类型：message/task_result/notify 等
    task_id: Optional[str] = None # 任务 ID
    message: Optional[str] = None # 消息内容
    session_id: Optional[str] = None
    success: bool = True
    reply_to: Optional[str] = None
    metadata: dict = {}


class OpenClawChatRequest(BaseModel):
    """OpenClaw 对话请求"""
    message: str
    session_id: Optional[str] = None


# ============================================
# 端点
# ============================================
@router.post("/event")
async def openclaw_event(req: OpenClawEventRequest, request: Request):
    """接收 OpenClaw 事件

    支持的事件类型：
    - task_result: 桌面宠物完成任务后通知 OpenClaw agent
    - message: 转发消息到 OpenClaw agent
    - notify: 通用通知
    """
    logger.info(f"[event] 收到事件: type={req.event_type}, task_id={req.task_id}")
    bridge = get_bridge()

    try:
        if req.event_type == "task_result":
            # 任务结果通知
            if not req.task_id:
                raise HTTPException(status_code=400, detail="task_result 事件需要 task_id")
            if not req.message:
                raise HTTPException(status_code=400, detail="task_result 事件需要 message")
            result = await bridge.inject_result(
                task_id=req.task_id,
                result=req.message,
                success=req.success,
                session_id=req.session_id,
                reply_to=req.reply_to,
            )
            logger.info(f"[event] task_result 处理完成: ok={result.get('ok')}")
            return {"status": "ok", "result": result}

        elif req.event_type == "message":
            # 普通消息转发
            if not req.message:
                raise HTTPException(status_code=400, detail="message 事件需要 message")
            chat_result = await bridge.chat(
                message=req.message, session_id=req.session_id
            )
            logger.info(f"[event] message 处理完成: ok={chat_result.ok}")
            return {
                "status": "ok" if chat_result.ok else "error",
                "content": chat_result.content,
                "error": chat_result.error,
                "session_id": chat_result.session_id,
                "elapsed_ms": chat_result.elapsed_ms,
            }

        elif req.event_type == "notify":
            # 通用通知（仅记录日志，不调用 agent）
            logger.info(f"[event] notify: {req.message}, metadata={req.metadata}")
            return {"status": "ok", "message": "通知已记录"}

        else:
            raise HTTPException(status_code=400, detail=f"未知事件类型: {req.event_type}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[event] 处理失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"事件处理失败: {e}")


@router.get("/status")
async def openclaw_status(request: Request):
    """OpenClaw 状态（健康检查 + 配置信息）"""
    logger.info("[status] 查询 OpenClaw 状态")
    bridge = get_bridge()
    try:
        result = await bridge.test_connection()
        logger.info(f"[status] 状态: {result.get('status')}")
        return result
    except Exception as e:
        logger.error(f"[status] 查询失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"状态查询失败: {e}")


@router.post("/chat")
async def openclaw_chat(req: OpenClawChatRequest, request: Request):
    """OpenClaw 对话

    向 OpenClaw agent 发送消息并获取回复。
    适用于查询外部消息渠道（微信/邮箱/飞书等）的信息或委派任务。
    """
    logger.info(f"[chat] 收到对话请求，消息长度={len(req.message)}")
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    bridge = get_bridge()
    try:
        result = await bridge.chat(message=req.message, session_id=req.session_id)
        logger.info(f"[chat] 完成: ok={result.ok}, 耗时={result.elapsed_ms}ms")
        return {
            "ok": result.ok,
            "content": result.content,
            "error": result.error,
            "session_id": result.session_id,
            "elapsed_ms": result.elapsed_ms,
        }
    except Exception as e:
        logger.error(f"[chat] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"OpenClaw 对话失败: {e}")
