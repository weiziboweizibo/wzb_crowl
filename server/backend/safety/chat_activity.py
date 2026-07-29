"""全局对话活跃状态跟踪

用于协调主对话与定时任务的资源竞争：
- LM Studio 配置为 parallel=1（单 slot），同时只能处理一个推理请求
- 主对话进行时，定时任务应推迟执行，避免排队超时
- 定时任务执行时，主对话也应感知（但主对话优先级更高，不阻塞）

设计要点：
- 线程安全（主对话在线程池中执行，定时任务也在线程池中执行）
- 带时间戳，支持超时自动清除（防止异常退出导致死锁）
- 每个 device_id 独立跟踪
"""
import threading
import time
from typing import Dict, Optional
from safety import get_logger

logger = get_logger("chat_activity")


class _ChatActivityTracker:
    """对话活跃状态跟踪器（线程安全单例）"""

    _instance: Optional["_ChatActivityTracker"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized"):
            return
        self._initialized = True
        # device_id -> {"active": bool, "since": float_timestamp, "type": str}
        self._states: Dict[str, dict] = {}
        self._state_lock = threading.Lock()
        # 超时自动清除（秒）：如果对话活跃状态超过此时间未更新，自动清除
        # 防止异常退出导致死锁
        self._timeout = 600.0  # 10 分钟

    def set_active(self, device_id: str, active: bool, chat_type: str = "chat") -> None:
        """设置指定设备的对话活跃状态

        Args:
            device_id: 设备 ID
            active: True=对话开始/进行中, False=对话结束
            chat_type: 对话类型（chat / chat_stream / chat_action）
        """
        with self._state_lock:
            if active:
                self._states[device_id] = {
                    "active": True,
                    "since": time.time(),
                    "type": chat_type,
                }
                logger.info(f"[ChatActivity] 设备 {device_id} 对话开始: type={chat_type}")
            else:
                if device_id in self._states:
                    duration = time.time() - self._states[device_id].get("since", 0)
                    logger.info(
                        f"[ChatActivity] 设备 {device_id} 对话结束: "
                        f"type={self._states[device_id].get('type', '?')}, "
                        f"耗时={duration:.1f}s"
                    )
                    del self._states[device_id]

    def is_active(self, device_id: str) -> bool:
        """检查指定设备的对话是否活跃

        自动清除超时的活跃状态（防止异常退出导致死锁）。
        """
        with self._state_lock:
            state = self._states.get(device_id)
            if state is None:
                return False
            # 超时自动清除
            if time.time() - state.get("since", 0) > self._timeout:
                logger.warning(
                    f"[ChatActivity] 设备 {device_id} 对话活跃状态超时 "
                    f"({self._timeout}s)，自动清除"
                )
                del self._states[device_id]
                return False
            return state.get("active", False)

    def is_any_active(self, exclude_device: str = None) -> bool:
        """检查是否有任何设备的对话活跃

        Args:
            exclude_device: 排除的设备 ID（不检查此设备）

        Returns:
            是否有其他设备对话活跃
        """
        with self._state_lock:
            now = time.time()
            # 清理超时状态
            expired = [
                did for did, s in self._states.items()
                if now - s.get("since", 0) > self._timeout
            ]
            for did in expired:
                logger.warning(
                    f"[ChatActivity] 设备 {did} 对话活跃状态超时 "
                    f"({self._timeout}s)，自动清除"
                )
                del self._states[did]

            for did, state in self._states.items():
                if exclude_device and did == exclude_device:
                    continue
                if state.get("active", False):
                    return True
            return False

    def get_active_info(self) -> Dict[str, dict]:
        """获取所有活跃对话的信息（用于调试/日志）"""
        with self._state_lock:
            return dict(self._states)


# 全局单例
_tracker = _ChatActivityTracker()


def set_chat_active(device_id: str, active: bool, chat_type: str = "chat") -> None:
    """设置指定设备的对话活跃状态"""
    _tracker.set_active(device_id, active, chat_type)


def is_chat_active(device_id: str) -> bool:
    """检查指定设备的对话是否活跃"""
    return _tracker.is_active(device_id)


def is_any_chat_active(exclude_device: str = None) -> bool:
    """检查是否有任何设备的对话活跃"""
    return _tracker.is_any_active(exclude_device)


def get_active_info() -> Dict[str, dict]:
    """获取所有活跃对话的信息"""
    return _tracker.get_active_info()
