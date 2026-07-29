"""重试装饰器。

支持指数退避、最大次数限制、异常类型过滤。
"""
import time
import functools
import threading
from typing import Callable, Any, Optional, Tuple, Type
from .logger import get_logger
from .exceptions import RetryExhaustedError

_logger = get_logger("safety.retry")


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    max_delay: float = 30.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    on_retry: Optional[Callable[[Exception, int, int], None]] = None,
):
    """重试装饰器。

    Args:
        max_attempts: 最大尝试次数（含首次）
        delay: 初始延迟秒数
        backoff: 退避倍数
        max_delay: 最大延迟秒数
        exceptions: 触发重试的异常类型
        on_retry: 重试回调函数 (exception, attempt, max_attempts)

    Returns:
        装饰后的函数
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            last_error = None
            current_delay = delay

            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_error = e
                    if attempt >= max_attempts:
                        _logger.error(
                            "[retry] %s 重试 %d 次后仍失败: %s: %s",
                            func.__name__,
                            attempt,
                            type(e).__name__,
                            e,
                        )
                        raise RetryExhaustedError(
                            f"{func.__name__} 重试 {max_attempts} 次后仍失败: {type(e).__name__}: {e}",
                            attempts=attempt,
                            last_error=e,
                        ) from e

                    if on_retry:
                        try:
                            on_retry(e, attempt, max_attempts)
                        except Exception:
                            pass

                    _logger.warning(
                        "[retry] %s 第 %d/%d 次失败，%.1fs 后重试: %s: %s",
                        func.__name__,
                        attempt,
                        max_attempts,
                        current_delay,
                        type(e).__name__,
                        e,
                    )

                    time.sleep(current_delay)
                    current_delay = min(current_delay * backoff, max_delay)

            # 不应该到这里
            raise RetryExhaustedError(
                f"{func.__name__} 重试耗尽",
                attempts=max_attempts,
                last_error=last_error,
            )

        return wrapper

    return decorator


def retry_on_exception(
    func: Callable,
    *args,
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    max_delay: float = 30.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    **kwargs,
) -> Any:
    """同步重试调用（非装饰器方式）。"""
    current_delay = delay
    last_error = None

    for attempt in range(1, max_attempts + 1):
        try:
            return func(*args, **kwargs)
        except exceptions as e:
            last_error = e
            if attempt >= max_attempts:
                _logger.error(
                    "[retry] %s 重试 %d 次后仍失败: %s: %s",
                    getattr(func, "__name__", "func"),
                    attempt,
                    type(e).__name__,
                    e,
                )
                raise RetryExhaustedError(
                    f"重试 {max_attempts} 次后仍失败: {type(e).__name__}: {e}",
                    attempts=attempt,
                    last_error=e,
                ) from e

            _logger.warning(
                "[retry] %s 第 %d/%d 次失败，%.1fs 后重试: %s: %s",
                getattr(func, "__name__", "func"),
                attempt,
                max_attempts,
                current_delay,
                type(e).__name__,
                e,
            )

            time.sleep(current_delay)
            current_delay = min(current_delay * backoff, max_delay)

    raise RetryExhaustedError(
        "重试耗尽",
        attempts=max_attempts,
        last_error=last_error,
    )
