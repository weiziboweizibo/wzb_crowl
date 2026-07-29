"""任务追踪系统：记录当前正在执行的任务、最近完成的历史、错误日志。

使用方式：
    from monitoring.task_tracker import track
    with track("chat_action", "用户消息：你好"):
        ...  # 业务逻辑

    # 或手动控制
    from monitoring.task_tracker import task_tracker
    tid = task_tracker.start("memory_search", "检索记忆: 猫咪")
    ...
    task_tracker.finish(tid, success=True, result="找到 3 条")
"""
import threading
import time
import traceback
from collections import deque
from typing import Any, Dict, List, Optional

from safety import get_logger

logger = get_logger("monitor.tasks")


class TaskTracker:
    """线程安全的任务追踪器。

    维护三个集合：
      - _active: 正在执行的任务
      - _history: 最近完成的历史（deque， maxlen=100）
      - _errors: 错误日志（deque，maxlen=50）
    """

    def __init__(self, max_active: int = 200, max_history: int = 100, max_errors: int = 50):
        self._active: Dict[str, Dict[str, Any]] = {}
        self._history: deque = deque(maxlen=max_history)
        self._errors: deque = deque(maxlen=max_errors)
        self._lock = threading.Lock()
        self._counter = 0

    def _new_id(self) -> str:
        """生成唯一任务 ID。"""
        self._counter += 1
        return f"task_{int(time.time())}_{self._counter}"

    def start(self, task_type: str, description: str, meta: Optional[Dict] = None) -> str:
        """开始一个任务，返回任务 ID。

        Args:
            task_type: 任务类型（chat / memory_search / code_stats 等）
            description: 任务描述
            meta: 附加元数据

        Returns:
            任务 ID（用于后续 finish/fail 调用）
        """
        tid = self._new_id()
        now = time.time()
        with self._lock:
            self._active[tid] = {
                "id": tid,
                "type": task_type,
                "description": description,
                "status": "running",
                "started_at": now,
                "started_at_str": time.strftime("%H:%M:%S", time.localtime(now)),
                "meta": meta or {},
            }
        logger.info(f"[Task] 开始: id={tid}, type={task_type}, desc={description[:80]}")
        return tid

    def finish(self, tid: str, success: bool = True, result: str = "", error: str = "") -> None:
        """完成一个任务，移入历史。

        Args:
            tid: 任务 ID
            success: 是否成功
            result: 结果摘要
            error: 错误信息（失败时）
        """
        now = time.time()
        with self._lock:
            task = self._active.pop(tid, None)
            if not task:
                logger.warning(f"[Task] 完成时找不到任务: id={tid}")
                return
            task["status"] = "success" if success else "failed"
            task["finished_at"] = now
            task["finished_at_str"] = time.strftime("%H:%M:%S", time.localtime(now))
            task["duration"] = round(now - task["started_at"], 2)
            task["result"] = (result or "")[:500]
            task["error"] = (error or "")[:1000]
            self._history.appendleft(task)
            if not success and error:
                self._errors.appendleft({
                    "time": task["finished_at_str"],
                    "task_type": task["type"],
                    "description": task["description"],
                    "error": task["error"][:500],
                })
        logger.info(
            f"[Task] 完成: id={tid}, success={success}, "
            f"duration={task['duration']}s"
        )

    def fail(self, tid: str, error: str) -> None:
        """标记任务失败。"""
        self.finish(tid, success=False, error=error)

    def get_active(self) -> List[Dict[str, Any]]:
        """返回正在执行的任务列表（含已耗时）。"""
        with self._lock:
            now = time.time()
            return [
                {**t, "elapsed": round(now - t["started_at"], 2)}
                for t in self._active.values()
            ]

    def get_history(self, limit: int = 30) -> List[Dict[str, Any]]:
        """返回最近完成的历史任务。"""
        with self._lock:
            return list(self._history)[:limit]

    def get_errors(self, limit: int = 30) -> List[Dict[str, Any]]:
        """返回最近的错误日志。"""
        with self._lock:
            return list(self._errors)[:limit]

    def get_status(self) -> Dict[str, Any]:
        """返回完整状态，供 /monitor/tasks 端点使用。"""
        with self._lock:
            active_count = len(self._active)
            total_completed = len(self._history)
            total_errors = len(self._errors)
        return {
            "active": self.get_active(),
            "history": self.get_history(30),
            "errors": self.get_errors(30),
            "active_count": active_count,
            "total_completed": total_completed,
            "total_errors": total_errors,
        }


# 全局单例
task_tracker = TaskTracker()


class _TrackedTask:
    """上下文管理器，自动记录开始/完成/异常。

    用法：
        with track("chat_action", "用户：你好"):
            ...
    """

    def __init__(self, task_type: str, description: str, meta: Optional[Dict] = None):
        self._type = task_type
        self._desc = description
        self._meta = meta
        self._tid: Optional[str] = None

    def __enter__(self) -> str:
        self._tid = task_tracker.start(self._type, self._desc, self._meta)
        return self._tid

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        if self._tid is None:
            return False
        if exc_type:
            err = "".join(traceback.format_exception(exc_type, exc_val, exc_tb))
            task_tracker.finish(self._tid, success=False, error=err)
        else:
            task_tracker.finish(self._tid, success=True)
        return False  # 不吞异常


def track(task_type: str, description: str, meta: Optional[Dict] = None) -> _TrackedTask:
    """创建一个被追踪的任务上下文。

    用法：
        with track("chat_action", "用户：你好"):
            ...
    """
    return _TrackedTask(task_type, description, meta)
