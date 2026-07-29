"""安全框架：统一日志、容错、降级、原子操作。

使用方式：
    from safety import get_logger, safe_call, atomic_write, degradation_manager
"""
from .logger import get_logger, setup_logging
from .exceptions import SafetyError, DegradedError, CircuitOpenError, AtomicWriteError, RetryExhaustedError
from .atomic import atomic_write, atomic_write_json, atomic_write_bytes, atomic_read_json
from .circuit_breaker import CircuitBreaker, circuit_call
from .retry import retry, retry_on_exception
from .degradation import degradation_manager, DegradationLevel

__all__ = [
    "get_logger",
    "setup_logging",
    "SafetyError",
    "DegradedError",
    "CircuitOpenError",
    "AtomicWriteError",
    "RetryExhaustedError",
    "atomic_write",
    "atomic_write_json",
    "atomic_write_bytes",
    "atomic_read_json",
    "CircuitBreaker",
    "circuit_call",
    "retry",
    "retry_on_exception",
    "degradation_manager",
    "DegradationLevel",
]
