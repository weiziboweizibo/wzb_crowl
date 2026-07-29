"""任务编排 FastAPI 路由

端点：
  GET  /tasks               — 获取任务列表（支持 status 过滤）
  GET  /tasks/events        — SSE 事件流（任务状态变化实时推送）
  POST /tasks/{task_id}/cancel — 取消任务
  GET  /tasks/count         — 获取任务计数（前端按钮显示）
"""
import asyncio
import json
import time
from typing import Optional

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel

from safety import get_logger

logger = get_logger("tasks.router")

router = APIRouter()


def _sse(data: dict) -> str:
    """格式化 SSE 事件"""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("")
@router.get("/")
async def list_tasks(request: Request, status: Optional[str] = None, limit: int = 100):
    """获取任务列表

    Query 参数：
      status: 任务状态过滤（pending/running/succeeded/failed/cancelled），None=全部
      limit:  返回最大条数（默认 100）
    """
    device_id = request.headers.get("X-Device-Id", "default")
    from storage.postgres import get_tasks
    tasks = get_tasks(device_id=device_id, status=status, limit=limit)
    return {"tasks": tasks, "count": len(tasks)}


@router.get("/count")
async def task_count(request: Request):
    """获取任务计数（前端按钮显示用）"""
    device_id = request.headers.get("X-Device-Id", "default")
    from storage.postgres import get_tasks
    pending = get_tasks(device_id=device_id, status="pending")
    running = get_tasks(device_id=device_id, status="running")
    succeeded = get_tasks(device_id=device_id, status="succeeded")
    failed = get_tasks(device_id=device_id, status="failed")
    return {
        "pending": len(pending),
        "running": len(running),
        "succeeded": len(succeeded),
        "failed": len(failed),
        "total": len(pending) + len(running) + len(succeeded) + len(failed),
        "active": len(pending) + len(running),
    }


@router.get("/events")
async def task_events(request: Request):
    """SSE 事件流：任务状态变化实时推送

    事件格式：
      data: {"type": "task_update", "task": {...}}
      data: {"type": "task_result", "task_id": "...", "result": "...", ...}
    """
    from .scheduler import subscribe, unsubscribe

    queue = await subscribe()

    async def event_generator():
        try:
            # 发送初始心跳
            yield _sse({"type": "connected", "timestamp": int(time.time() * 1000)})

            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30)
                    yield _sse(event)
                except asyncio.TimeoutError:
                    # 发送心跳保持连接
                    yield _sse({"type": "heartbeat", "timestamp": int(time.time() * 1000)})
        finally:
            await unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, request: Request):
    """取消任务（只有 pending 状态的任务可以取消）"""
    device_id = request.headers.get("X-Device-Id", "default")
    from storage.postgres import cancel_task as db_cancel_task

    success = db_cancel_task(task_id, device_id)
    if not success:
        raise HTTPException(400, "取消失败（任务不存在或状态非 pending）")
    return {"success": True, "task_id": task_id}
