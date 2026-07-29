"""断路器模式。

连续失败超过阈值时打开断路器，暂停调用一段时间后自动半开尝试恢复。
状态：closed（正常）→ open（熔断）→ half_open（试探）→ closed / open
"""
import time
import threading
from typing import Callable, Any, Optional
from .logger import get_logger
from .exceptions import CircuitOpenError

_logger = get_logger("safety.circuit_breaker")


class CircuitBreaker:
    """断路器。

    Args:
        name: 断路器名称
        failure_threshold: 连续失败次数阈值
        reset_timeout: 熔断后等待恢复的秒数
        half_open_max_calls: 半开状态下最大试探调用次数
    """

    STATE_CLOSED = "closed"
    STATE_OPEN = "open"
    STATE_HALF_OPEN = "half_open"

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        reset_timeout: float = 60.0,
        half_open_max_calls: int = 1,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.half_open_max_calls = half_open_max_calls

        self._state = self.STATE_CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time = 0.0
        self._half_open_calls = 0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == self.STATE_OPEN:
                # 检查是否到了恢复时间
                if time.time() - self._last_failure_time >= self.reset_timeout:
                    self._state = self.STATE_HALF_OPEN
                    self._half_open_calls = 0
                    _logger.info("[%s] 断路器 -> half_open（试探恢复）", self.name)
            return self._state

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """通过断路器调用函数。"""
        current_state = self.state

        if current_state == self.STATE_OPEN:
            _logger.warning("[%s] 断路器已打开，拒绝调用", self.name)
            raise CircuitOpenError(
                f"断路器 {self.name} 已打开，连续失败 {self._failure_count} 次",
                component=self.name,
                reset_after=self.reset_timeout,
            )

        if current_state == self.STATE_HALF_OPEN:
            with self._lock:
                if self._half_open_calls >= self.half_open_max_calls:
                    raise CircuitOpenError(
                        f"断路器 {self.name} 半开状态调用已满",
                        component=self.name,
                        reset_after=self.reset_timeout,
                    )
                self._half_open_calls += 1

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        with self._lock:
            if self._state == self.STATE_HALF_OPEN:
                self._success_count += 1
                if self._success_count >= self.half_open_max_calls:
                    self._state = self.STATE_CLOSED
                    self._failure_count = 0
                    self._success_count = 0
                    _logger.info("[%s] 断路器 -> closed（恢复正常）", self.name)
            else:
                self._failure_count = 0

    def _on_failure(self):
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()

            if self._state == self.STATE_HALF_OPEN:
                self._state = self.STATE_OPEN
                _logger.warning("[%s] 断路器 half_open -> open（试探失败）", self.name)
            elif self._failure_count >= self.failure_threshold:
                self._state = self.STATE_OPEN
                _logger.error(
                    "[%s] 断路器 closed -> open（连续失败 %d 次）",
                    self.name,
                    self._failure_count,
                )

    def reset(self):
        """手动重置断路器。"""
        with self._lock:
            self._state = self.STATE_CLOSED
            self._failure_count = 0
            self._success_count = 0
            self._half_open_calls = 0
        _logger.info("[%s] 断路器已手动重置", self.name)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "state": self.state,
            "failure_count": self._failure_count,
            "failure_threshold": self.failure_threshold,
            "reset_timeout": self.reset_timeout,
        }


# 全局断路器注册表
_breakers: dict = {}
_breakers_lock = threading.Lock()


def get_breaker(name: str, **kwargs) -> CircuitBreaker:
    """获取或创建全局断路器。"""
    with _breakers_lock:
        if name not in _breakers:
            _breakers[name] = CircuitBreaker(name, **kwargs)
        return _breakers[name]


def circuit_call(
    name: str,
    func: Callable,
    *args,
    failure_threshold: int = 5,
    reset_timeout: float = 60.0,
    **kwargs,
) -> Any:
    """通过断路器调用函数（便捷方法）。"""
    breaker = get_breaker(name, failure_threshold=failure_threshold, reset_timeout=reset_timeout)
    return breaker.call(func, *args, **kwargs)


def get_all_breaker_stats() -> list:
    """获取所有断路器状态。"""
    with _breakers_lock:
        return [b.to_dict() for b in _breakers.values()]
