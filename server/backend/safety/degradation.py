"""降级管理器。

当组件不可恢复地失败时，执行降级策略并向用户报告。
降级级别：
  NORMAL   — 正常运行
  DEGRADED — 降级运行（功能部分可用）
  CRITICAL — 严重降级（核心功能受限）
  OFFLINE  — 离线（不可用）
"""
import time
import threading
from typing import Callable, Optional, Dict, List
from enum import Enum
from dataclasses import dataclass, field
from .logger import get_logger

_logger = get_logger("safety.degradation")


class DegradationLevel(Enum):
    NORMAL = "normal"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    OFFLINE = "offline"


@dataclass
class DegradationEvent:
    """降级事件记录。"""
    component: str           # 组件名（如 "LLM", "Memory", "MCP"）
    level: DegradationLevel  # 降级级别
    message: str             # 降级原因
    fallback: str            # 降级后的替代方案描述
    timestamp: float = field(default_factory=time.time)
    user_notified: bool = False  # 是否已通知用户
    recovered: bool = False      # 是否已恢复


class DegradationManager:
    """降级管理器（单例）。

    功能：
    - 记录各组件降级状态
    - 提供降级通知回调（前端可注册）
    - 组件恢复时自动清除降级状态
    - 提供历史降级记录查询
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._events: Dict[str, DegradationEvent] = {}  # component -> latest event
        self._history: List[DegradationEvent] = []
        self._max_history = 100
        self._notify_callbacks: List[Callable[[DegradationEvent], None]] = []

    def register_notify_callback(self, callback: Callable[[DegradationEvent], None]):
        """注册降级通知回调（前端可注册 SSE 推送）。"""
        self._notify_callbacks.append(callback)

    def report_degradation(
        self,
        component: str,
        level: DegradationLevel,
        message: str,
        fallback: str,
        notify_user: bool = True,
    ):
        """报告组件降级。"""
        event = DegradationEvent(
            component=component,
            level=level,
            message=message,
            fallback=fallback,
        )

        with self._lock:
            self._events[component] = event
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

        level_name = level.value.upper()
        _logger.warning("[degradation] %s -> %s: %s (fallback: %s)", component, level_name, message, fallback)

        if notify_user:
            event.user_notified = True
            for cb in self._notify_callbacks:
                try:
                    cb(event)
                except Exception as e:
                    _logger.error("[degradation] 通知回调失败: %s", e)

    def report_recovery(self, component: str):
        """报告组件恢复。"""
        with self._lock:
            event = self._events.pop(component, None)
            if event:
                event.recovered = True
                _logger.info("[degradation] %s 已恢复正常", component)
                for cb in self._notify_callbacks:
                    try:
                        cb(event)
                    except Exception:
                        pass

    def get_status(self) -> Dict[str, dict]:
        """获取当前所有降级状态。"""
        with self._lock:
            return {
                comp: {
                    "component": e.component,
                    "level": e.level.value,
                    "message": e.message,
                    "fallback": e.fallback,
                    "timestamp": e.timestamp,
                }
                for comp, e in self._events.items()
            }

    def get_history(self, limit: int = 20) -> List[dict]:
        """获取降级历史。"""
        with self._lock:
            recent = self._history[-limit:]
            return [
                {
                    "component": e.component,
                    "level": e.level.value,
                    "message": e.message,
                    "fallback": e.fallback,
                    "timestamp": e.timestamp,
                    "recovered": e.recovered,
                }
                for e in recent
            ]

    def is_degraded(self, component: str) -> bool:
        """检查组件是否处于降级状态。"""
        with self._lock:
            return component in self._events

    def get_level(self, component: str) -> DegradationLevel:
        """获取组件降级级别。"""
        with self._lock:
            event = self._events.get(component)
            return event.level if event else DegradationLevel.NORMAL

    def clear(self):
        """清除所有降级状态（重置用）。"""
        with self._lock:
            self._events.clear()
            self._history.clear()


# 全局单例
degradation_manager = DegradationManager()
