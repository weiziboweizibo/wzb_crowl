"""SENTINEL-OSINT 分布式 GPU 互斥锁

RTX 4080S 16GB 单卡命脉，确保同一时刻只有一个 GPU 任务运行。
Redis 不可用时降级为无锁模式（记录警告，不阻塞业务）。
"""
import redis
import time
import functools
import asyncio
import logging

logger = logging.getLogger(__name__)


class GPUMutex:
    """Redis 分布式 GPU 互斥锁

    用于协调多 LLM 实例（32B/VL-8B）对单 GPU 的访问。
    默认超时 300 秒，自旋间隔 0.5 秒。
    """
    def __init__(self, redis_url="redis://localhost:6379/2", lock_key="gpu_lock",
                 default_timeout=300, spin_interval=0.5):
        self.redis_url = redis_url
        self.lock_key = lock_key
        self.default_timeout = default_timeout
        self.spin_interval = spin_interval
        self._redis = None  # 延迟初始化

    def _get_redis(self):
        if self._redis is None:
            try:
                self._redis = redis.from_url(self.redis_url, decode_responses=True)
                self._redis.ping()
            except Exception as e:
                logger.warning(f"Redis 不可用，GPU 锁降级为无锁模式: {e}")
                self._redis = None
        return self._redis

    def acquire(self, holder: str = "unknown", timeout: int = None) -> bool:
        """阻塞获取 GPU 锁，超时返回 False"""
        timeout = timeout or self.default_timeout
        r = self._get_redis()
        if r is None:
            return True  # Redis 不可用时降级为无锁
        deadline = time.time() + timeout
        while True:
            try:
                if r.setnx(self.lock_key, holder):
                    r.expire(self.lock_key, timeout)
                    logger.info(f"GPU 锁已获取: {holder}, 超时 {timeout}s")
                    return True
            except Exception as e:
                logger.warning(f"获取 GPU 锁异常: {e}")
                return True  # Redis 异常时降级
            if time.time() > deadline:
                logger.warning(f"GPU 锁等待超时: {holder}, {timeout}s")
                return False
            time.sleep(self.spin_interval)

    def release(self, holder: str = "unknown") -> bool:
        """释放 GPU 锁（仅持有者可释放）"""
        r = self._get_redis()
        if r is None:
            return True
        try:
            current = r.get(self.lock_key)
            if current == holder:
                r.delete(self.lock_key)
                logger.info(f"GPU 锁已释放: {holder}")
                return True
            return False
        except Exception:
            return False

    async def acquire_async(self, holder: str = "unknown", timeout: int = None) -> bool:
        """异步获取 GPU 锁"""
        return await asyncio.to_thread(self.acquire, holder, timeout)

    async def release_async(self, holder: str = "unknown") -> bool:
        """异步释放 GPU 锁"""
        return await asyncio.to_thread(self.release, holder)


def gpu_locked(holder: str = "task", timeout: int = 300):
    """装饰器：自动获取/释放 GPU 锁

    用于标注需要 GPU 的异步函数。
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            mutex = GPUMutex()
            acquired = await mutex.acquire_async(holder=holder, timeout=timeout)
            if not acquired:
                raise TimeoutError(f"GPU 锁等待超时: {holder}, {timeout}s")
            try:
                return await func(*args, **kwargs)
            finally:
                await mutex.release_async(holder=holder)
        return wrapper
    return decorator


# 全局单例
_gpu_mutex: GPUMutex = None


def get_gpu_mutex() -> GPUMutex:
    """获取全局 GPU 互斥锁单例"""
    global _gpu_mutex
    if _gpu_mutex is None:
        _gpu_mutex = GPUMutex()
    return _gpu_mutex
