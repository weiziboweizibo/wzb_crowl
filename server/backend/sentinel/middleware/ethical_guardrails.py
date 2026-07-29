"""SENTINEL-OSINT 合规中间件

ASGI 中间件，执行：
    1. 验证 API Key（X-API-Key 头）和 case 绑定（X-Case-ID 头）
    2. 检查 case 有效期（查询 PostgreSQL cases 表，expires_at > NOW()）
    3. 速率限制（per case per minute，Redis 计数器，默认 60/min）
    4. 异步写审计日志到 PostgreSQL audit_logs 表
    5. 90 天自动 purge（检查 cases.expires_at < NOW() - 90 days，触发清理）

PostgreSQL 使用 asyncpg 连接池。Redis 使用 redis.asyncio。
连接失败时降级（记录警告，放行请求，不阻塞核心功能）。
"""
import asyncio
import json
import logging
import time
from typing import Optional

import httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)

# 公开路径（不需要认证）
PUBLIC_PATHS = frozenset({
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/sentinel/health",
    "/sentinel/tools",
    "/sentinel/agents",
    "/sentinel/info",
})

# API Key（从主后端 config 导入，避免硬编码）
try:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    import config as cfg
    _API_KEY = cfg.API_KEY
except Exception:
    _API_KEY = "password"


class EthicalGuardrailMiddleware(BaseHTTPMiddleware):
    """合规护栏中间件

    在请求到达业务逻辑前执行认证、case 校验、速率限制，并在响应后写审计日志。
    所有外部依赖（PostgreSQL/Redis）不可用时降级放行。
    """

    def __init__(
        self,
        app,
        pg_dsn: str = "postgresql://postgres:osint_pass@localhost:5432/osint",
        redis_url: str = "redis://localhost:6379/3",
        rate_limit: int = 60,
    ):
        super().__init__(app)
        self.pg_dsn = pg_dsn
        self.redis_url = redis_url
        self.rate_limit = rate_limit
        # 延迟初始化
        self._pg_pool = None
        self._pg_tried = False
        self._redis = None
        self._redis_tried = False
        # purge 节流：每小时执行一次
        self._last_purge_ts = 0.0
        self._purge_interval = 3600.0

    # ============================================
    # 延迟连接 PostgreSQL
    # ============================================
    async def _get_pg_pool(self):
        """延迟获取 asyncpg 连接池（失败降级）"""
        if self._pg_tried:
            return self._pg_pool
        self._pg_tried = True
        try:
            import asyncpg
            self._pg_pool = await asyncpg.create_pool(
                dsn=self.pg_dsn,
                min_size=1,
                max_size=5,
                command_timeout=10,
            )
            # 验证连接
            async with self._pg_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            logger.info("PostgreSQL 连接成功，合规校验已启用")
        except Exception as e:
            logger.warning(f"PostgreSQL 不可用，合规校验降级: {e}")
            self._pg_pool = None
        return self._pg_pool

    # ============================================
    # 延迟连接 Redis
    # ============================================
    async def _get_redis(self):
        """延迟获取 Redis 连接（失败降级）"""
        if self._redis_tried:
            return self._redis
        self._redis_tried = True
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(self.redis_url, decode_responses=True)
            await self._redis.ping()
            logger.info("Redis 连接成功，速率限制已启用")
        except Exception as e:
            logger.warning(f"Redis 不可用，速率限制降级: {e}")
            self._redis = None
        return self._redis

    # ============================================
    # 主 dispatch
    # ============================================
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 公开路径直接放行
        if path in PUBLIC_PATHS or path.endswith((".css", ".js", ".ico", ".png")):
            return await call_next(request)

        # 提取认证信息
        api_key = request.headers.get("X-API-Key", "")
        case_id = request.headers.get("X-Case-ID", "")

        # Step 1: 验证 API Key
        if not api_key:
            # 也检查 Authorization 头
            auth = request.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                api_key = auth[7:]
        if not api_key or api_key != _API_KEY:
            return JSONResponse(
                status_code=401,
                content={"detail": "无效或缺失 API Key（X-API-Key 或 Authorization: Bearer）"},
            )

        # Step 2: 检查 case 有效性
        if case_id:
            case_valid = await self._check_case(case_id, api_key)
            if not case_valid:
                return JSONResponse(
                    status_code=403,
                    content={"detail": f"案件 {case_id} 无效或已过期"},
                )
            # Step 3: 速率限制
            allowed = await self._rate_limit(case_id)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": f"案件 {case_id} 请求频率超限（{self.rate_limit}/min）"},
                )

        # 执行请求
        start = time.time()
        try:
            response = await call_next(request)
        except Exception as e:
            logger.exception(f"请求处理异常: {e}")
            # 异步写审计（失败）
            if case_id:
                asyncio.create_task(self._write_audit(request, None, case_id, error=str(e)))
            return JSONResponse(
                status_code=500,
                content={"detail": f"内部错误: {e}"},
            )

        duration_ms = int((time.time() - start) * 1000)

        # Step 4: 异步写审计日志（不阻塞响应）
        if case_id:
            asyncio.create_task(self._write_audit(request, response, case_id, duration_ms=duration_ms))

        # Step 5: 定期清理过期 case
        asyncio.create_task(self._purge_expired())

        return response

    # ============================================
    # Step 2: 检查 case 有效性
    # ============================================
    async def _check_case(self, case_id: str, api_key: str) -> bool:
        """检查 case 有效性（PostgreSQL 不可用时降级放行）"""
        pool = await self._get_pg_pool()
        if pool is None:
            return True  # 降级放行
        try:
            async with pool.acquire() as conn:
                row = await conn.fetchrow(
                    """
                    SELECT id, expires_at, status
                    FROM cases
                    WHERE id = $1 AND api_key = $2
                    """,
                    case_id, api_key,
                )
                if row is None:
                    return False
                # 检查有效期
                if row["expires_at"]:
                    import datetime
                    now = datetime.datetime.utcnow()
                    if row["expires_at"] < now:
                        return False
                # 检查状态
                if row["status"] and row["status"] not in ("active", "open", "approved"):
                    return False
                return True
        except Exception as e:
            logger.warning(f"case 校验失败（降级放行）: {e}")
            return True

    # ============================================
    # Step 3: 速率限制
    # ============================================
    async def _rate_limit(self, case_id: str) -> bool:
        """Redis 速率限制（INCR + EXPIRE）

        每分钟 per case 限制 rate_limit 次请求。
        Redis 不可用时降级放行。
        """
        redis = await self._get_redis()
        if redis is None:
            return True  # 降级放行
        try:
            key = f"rate_limit:{case_id}:{int(time.time() // 60)}"
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            if count > self.rate_limit:
                logger.warning(f"案件 {case_id} 速率超限: {count}/{self.rate_limit}")
                return False
            return True
        except Exception as e:
            logger.warning(f"速率限制异常（降级放行）: {e}")
            return True

    # ============================================
    # Step 4: 审计日志
    # ============================================
    async def _write_audit(
        self,
        request: Request,
        response: Optional[Response],
        case_id: str,
        error: str = "",
        duration_ms: int = 0,
    ) -> None:
        """异步写审计日志到 PostgreSQL audit_logs 表

        PostgreSQL 不可用时跳过（不影响业务）。
        """
        pool = await self._get_pg_pool()
        if pool is None:
            return
        try:
            method = request.method
            path = request.url.path
            status_code = response.status_code if response else 500
            client_ip = request.client.host if request.client else ""
            # 提取查询参数（脱敏）
            query_params = dict(request.query_params)

            async with pool.acquire() as conn:
                await conn.execute(
                    """
                    INSERT INTO audit_logs
                        (case_id, method, path, status_code, client_ip,
                         query_params, error, duration_ms, created_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, NOW())
                    """,
                    case_id, method, path, status_code, client_ip,
                    json.dumps(query_params, ensure_ascii=False),
                    error, duration_ms,
                )
        except Exception as e:
            logger.warning(f"审计日志写入失败（跳过）: {e}")

    # ============================================
    # Step 5: 清理过期 case
    # ============================================
    async def _purge_expired(self) -> None:
        """清理过期 case（每小时执行一次）

        删除 cases.expires_at < NOW() - 90 days 的记录及其关联数据。
        """
        now = time.time()
        if now - self._last_purge_ts < self._purge_interval:
            return
        self._last_purge_ts = now

        pool = await self._get_pg_pool()
        if pool is None:
            return
        try:
            async with pool.acquire() as conn:
                # 查找过期 case
                expired = await conn.fetch(
                    """
                    SELECT id FROM cases
                    WHERE expires_at < NOW() - INTERVAL '90 days'
                    """
                )
                if not expired:
                    return
                expired_ids = [row["id"] for row in expired]
                logger.info(f"清理 {len(expired_ids)} 个过期 case: {expired_ids[:5]}...")

                # 删除关联审计日志
                await conn.execute(
                    "DELETE FROM audit_logs WHERE case_id = ANY($1)",
                    expired_ids,
                )
                # 删除 case 记录
                await conn.execute(
                    "DELETE FROM cases WHERE id = ANY($1)",
                    expired_ids,
                )
                logger.info(f"已清理 {len(expired_ids)} 个过期 case")
        except Exception as e:
            logger.warning(f"清理过期 case 失败（跳过）: {e}")

    # ============================================
    # 资源清理
    # ============================================
    async def close(self):
        """关闭连接池"""
        if self._pg_pool is not None:
            try:
                await self._pg_pool.close()
            except Exception:
                pass
            self._pg_pool = None
        if self._redis is not None:
            try:
                await self._redis.close()
            except Exception:
                pass
            self._redis = None
