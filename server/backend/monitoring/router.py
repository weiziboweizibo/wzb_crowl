"""系统监控路由（FastAPI APIRouter）

端点：
  GET /monitor/system — 系统资源监控数据（CPU / 内存 / 硬盘 / 网络 / GPU）
  GET /monitor/tasks  — 任务追踪数据（正在执行 / 历史 / 错误）
"""
import asyncio

from fastapi import APIRouter

from safety import get_logger

logger = get_logger("monitor.router")

router = APIRouter()


@router.get("/system")
async def monitor_system():
    """返回系统资源快照。"""
    from .system_monitor import get_system_stats
    try:
        result = await asyncio.to_thread(get_system_stats)
        logger.debug(
            f"[monitor/system] CPU={result.get('system', {}).get('cpu_percent')}%, "
            f"MEM={result.get('system', {}).get('memory_percent')}%"
        )
        return result
    except Exception as e:
        logger.error(f"[monitor/system] 失败: {type(e).__name__}: {e}")
        return {"error": f"{type(e).__name__}: {str(e)}"}


@router.get("/tasks")
async def monitor_tasks():
    """返回任务追踪状态。"""
    from .task_tracker import task_tracker
    try:
        result = task_tracker.get_status()
        logger.debug(
            f"[monitor/tasks] active={result['active_count']}, "
            f"completed={result['total_completed']}, errors={result['total_errors']}"
        )
        return result
    except Exception as e:
        logger.error(f"[monitor/tasks] 失败: {type(e).__name__}: {e}")
        return {"error": f"{type(e).__name__}: {str(e)}"}
