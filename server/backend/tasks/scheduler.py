"""任务调度器

后台协程，定期扫描到期任务并异步执行。

工作流程：
  1. 每 5 秒扫描一次数据库中的到期待执行任务（status='pending' AND scheduled_at <= now）
  2. 对每个到期任务：
     a. 原子更新状态为 running（防止重复执行）
     b. 异步执行任务（调用 TaskOrchestrator）
     c. 更新状态为 succeeded/failed
  3. 通过事件队列广播任务状态变化（供 SSE 端点推送）

冲突避免：
  - LM Studio 配置为 parallel=1（单 slot），同时只能处理一个推理请求
  - 主对话进行时，定时任务推迟执行，避免排队超时
  - 使用 asyncio.Semaphore 限制定时任务并发数为 1
  - 任务推迟超过 _MAX_DEFER_SECONDS 后强制执行（避免永远无法执行）

参考 main.py 的 _periodic_process_cleanup 模式实现优雅停止。
"""
import asyncio
import time
from typing import Any, Dict, List, Optional

from safety import get_logger

logger = get_logger("tasks.scheduler")

# 调度间隔（秒）
_SCAN_INTERVAL = 5

# 定时任务最大并发数（LM Studio parallel=1，同时只允许一个定时任务执行）
_TASK_SEMAPHORE = asyncio.Semaphore(1)

# 任务推迟最大时间（秒）：超过此时间后强制执行，即使主对话仍活跃
# 避免"用户一直对话 → 定时任务永远无法执行"的问题
_MAX_DEFER_SECONDS = 120

# 事件订阅者列表（SSE 端点注册的 asyncio.Queue）
_subscribers: List[asyncio.Queue] = []
_subscribers_lock = asyncio.Lock()


async def subscribe() -> asyncio.Queue:
    """订阅任务事件（供 SSE 端点使用）

    Returns:
        asyncio.Queue，从中读取事件字典
    """
    queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    async with _subscribers_lock:
        _subscribers.append(queue)
    logger.info(f"[TaskScheduler] 新订阅者注册，当前订阅者数={len(_subscribers)}")
    return queue


async def unsubscribe(queue: asyncio.Queue):
    """取消订阅"""
    async with _subscribers_lock:
        if queue in _subscribers:
            _subscribers.remove(queue)
    logger.info(f"[TaskScheduler] 订阅者取消，当前订阅者数={len(_subscribers)}")


async def _broadcast(event: Dict[str, Any]):
    """广播事件到所有订阅者"""
    async with _subscribers_lock:
        dead = []
        for q in _subscribers:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                logger.warning("[TaskScheduler] 订阅者队列已满，丢弃事件")
                dead.append(q)
            except Exception as e:
                logger.warning(f"[TaskScheduler] 广播事件失败: {e}")
                dead.append(q)
        # 清理失效的订阅者
        for q in dead:
            if q in _subscribers:
                _subscribers.remove(q)


async def start_task_scheduler(app):
    """启动任务调度器后台协程

    在 main.py 的 startup_event 中调用：
        asyncio.create_task(start_task_scheduler(app))

    Args:
        app: FastAPI 应用实例（用于读取 app.state.loop）
    """
    app.state.stop_task_scheduler = False
    logger.info(
        f"[TaskScheduler] 任务调度器已启动，扫描间隔={_SCAN_INTERVAL}s"
    )

    while not getattr(app.state, "stop_task_scheduler", False):
        try:
            await _scan_and_execute(app)
        except Exception as e:
            logger.error(f"[TaskScheduler] 扫描异常: {type(e).__name__}: {e}", exc_info=True)

        # 等待下一次扫描
        for _ in range(_SCAN_INTERVAL):
            if getattr(app.state, "stop_task_scheduler", False):
                break
            await asyncio.sleep(1)

    logger.info("[TaskScheduler] 任务调度器已停止")


async def _scan_and_execute(app):
    """扫描到期任务并异步执行

    冲突避免逻辑：
    - 检查主对话是否活跃（is_any_chat_active）
    - 如果活跃且任务推迟未超过 _MAX_DEFER_SECONDS，跳过本次执行（保持 pending）
    - 如果推迟超过 _MAX_DEFER_SECONDS，强制执行（避免永远无法执行）
    """
    from storage.postgres import get_pending_tasks, update_task_status
    from safety.chat_activity import is_any_chat_active, get_active_info

    now_ms = int(time.time() * 1000)
    pending_tasks = get_pending_tasks(now_ms)

    if not pending_tasks:
        return

    logger.info(f"[TaskScheduler] 发现 {len(pending_tasks)} 个到期任务")

    # 检查主对话是否活跃
    chat_active = is_any_chat_active()
    if chat_active:
        active_info = get_active_info()
        logger.info(
            f"[TaskScheduler] 主对话活跃中，检查定时任务是否可推迟: "
            f"active_devices={list(active_info.keys())}"
        )

    for task in pending_tasks:
        task_id = task.get("task_id", "")
        scheduled_at = task.get("scheduled_at", 0)

        # 如果主对话活跃，检查任务是否可以推迟
        if chat_active:
            # 计算任务已推迟时间（当前时间 - 计划执行时间）
            defer_seconds = (now_ms - scheduled_at) / 1000.0 if scheduled_at else 0

            if defer_seconds < _MAX_DEFER_SECONDS:
                # 推迟执行，保持 pending 状态
                logger.info(
                    f"[TaskScheduler] 任务 {task_id} 推迟执行 "
                    f"(主对话活跃, 已推迟={defer_seconds:.0f}s, "
                    f"最大推迟={_MAX_DEFER_SECONDS}s): "
                    f"content='{task.get('content', '')[:60]}'"
                )
                continue
            else:
                # 超过最大推迟时间，强制执行
                logger.warning(
                    f"[TaskScheduler] 任务 {task_id} 推迟超过 {_MAX_DEFER}s，强制执行 "
                    f"(已推迟={defer_seconds:.0f}s)"
                )

        # 原子更新为 running（防止重复执行）
        updated = update_task_status(task_id, "running")
        if not updated:
            logger.warning(f"[TaskScheduler] 任务 {task_id} 状态更新为 running 失败，跳过")
            continue

        # 广播状态变化
        task["status"] = "running"
        task["started_at"] = now_ms
        await _broadcast({
            "type": "task_update",
            "task": _task_to_public(task),
        })

        # 异步执行任务（使用信号量限制并发，不阻塞调度循环）
        asyncio.create_task(_execute_task_with_semaphore(task, app))


async def _execute_task_with_semaphore(task: Dict[str, Any], app):
    """使用信号量限制并发的任务执行包装器

    确保同一时间只有一个定时任务在执行（避免 LM Studio 单 slot 冲突）。
    """
    async with _TASK_SEMAPHORE:
        await _execute_task_with_handling(task, app)


async def _execute_task_with_handling(task: Dict[str, Any], app):
    """执行单个任务并处理结果（异步包装）

    在线程池中执行任务（因为 TaskOrchestrator.execute_task 是同步阻塞调用），
    然后更新状态并广播事件。
    """
    from storage.postgres import update_task_status
    from .orchestrator import get_task_orchestrator

    task_id = task.get("task_id", "")
    content = task.get("content", "")[:200]
    logger.info(f"[TaskScheduler] 开始执行任务: task_id={task_id}, content='{content}'")

    try:
        orchestrator = get_task_orchestrator()
        # 在线程池中执行（避免阻塞事件循环）
        result = await asyncio.to_thread(orchestrator.execute_task, task)

        success = result.get("success", False)
        result_text = result.get("result", "")
        error_text = result.get("error", "")
        timeline = result.get("timeline", [])

        if success:
            update_task_status(task_id, "succeeded", result=result_text)
            logger.info(f"[TaskScheduler] 任务成功: task_id={task_id}, result_len={len(result_text)}")
        else:
            update_task_status(task_id, "failed", error=error_text or "未知错误")
            logger.warning(f"[TaskScheduler] 任务失败: task_id={task_id}, error={error_text}")

        # 广播最终状态
        task["status"] = "succeeded" if success else "failed"
        task["result"] = result_text
        task["error"] = error_text
        task["finished_at"] = int(time.time() * 1000)
        await _broadcast({
            "type": "task_update",
            "task": _task_to_public(task),
        })

        # 广播任务结果消息（前端可将其作为新消息显示）
        # 带 timeline 字段，前端可渲染思考+工具调用+回复（与主对话格式一致）
        await _broadcast({
            "type": "task_result",
            "task_id": task_id,
            "title": task.get("title", ""),
            "content": task.get("content", ""),
            "result": result_text,
            "success": success,
            "scheduled_at": task.get("scheduled_at"),
            "timeline": timeline,
        })

        # 将任务结果持久化到聊天历史（重开页面时可通过 loadHistory 恢复）
        try:
            from chat.history import save_message
            device_id = task.get("device_id", "")
            title = task.get("title", "")
            # 组装 assistant 消息内容（含任务标识，便于前端识别）
            history_content = result_text or (error_text or "任务执行失败")
            save_message(
                device_id=device_id,
                role="assistant",
                content=history_content,
                thinking=None,
                tool_calls=None,
                timeline=timeline if timeline else None,
            )
            logger.info(f"[TaskScheduler] 任务结果已保存到聊天历史: task_id={task_id}, device={device_id}")
        except Exception as save_err:
            logger.warning(f"[TaskScheduler] 保存任务结果到聊天历史失败: {type(save_err).__name__}: {save_err}")

    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(f"[TaskScheduler] 任务执行异常: task_id={task_id}, {error_msg}", exc_info=True)
        update_task_status(task_id, "failed", error=error_msg)

        task["status"] = "failed"
        task["error"] = error_msg
        task["finished_at"] = int(time.time() * 1000)
        await _broadcast({
            "type": "task_update",
            "task": _task_to_public(task),
        })


def _task_to_public(task: Dict[str, Any]) -> Dict[str, Any]:
    """将内部任务字典转换为前端可用的公开格式"""
    return {
        "task_id": task.get("task_id", ""),
        "device_id": task.get("device_id", ""),
        "title": task.get("title", ""),
        "content": task.get("content", ""),
        "scheduled_at": task.get("scheduled_at"),
        "status": task.get("status", ""),
        "result": task.get("result"),
        "error": task.get("error"),
        "created_at": task.get("created_at"),
        "started_at": task.get("started_at"),
        "finished_at": task.get("finished_at"),
    }
