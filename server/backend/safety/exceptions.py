"""自定义异常层级。

所有安全框架相关异常都继承自 SafetyError。
"""
from typing import Optional, Any


class SafetyError(Exception):
    """安全框架基础异常。"""

    def __init__(self, message: str, *, component: str = "", recoverable: bool = True):
        super().__init__(message)
        self.component = component
        self.recoverable = recoverable


class DegradedError(SafetyError):
    """降级后仍无法提供服务时抛出。"""

    def __init__(self, message: str, *, component: str = "", degraded_to: str = ""):
        super().__init__(message, component=component, recoverable=False)
        self.degraded_to = degraded_to


class CircuitOpenError(SafetyError):
    """断路器打开时抛出，表示连续失败过多，暂停调用。"""

    def __init__(self, message: str, *, component: str = "", reset_after: float = 60.0):
        super().__init__(message, component=component, recoverable=True)
        self.reset_after = reset_after


class AtomicWriteError(SafetyError):
    """原子写入失败时抛出。"""

    def __init__(self, message: str, *, path: str = "", cause: Optional[Exception] = None):
        super().__init__(message, component="atomic", recoverable=False)
        self.path = path
        self.cause = cause


class RetryExhaustedError(SafetyError):
    """重试次数用尽时抛出。"""

    def __init__(self, message: str, *, attempts: int = 0, last_error: Optional[Exception] = None):
        super().__init__(message, component="retry", recoverable=True)
        self.attempts = attempts
        self.last_error = last_error
