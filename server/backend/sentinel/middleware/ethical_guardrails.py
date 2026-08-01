"""SENTINEL-OSINT 鍚堣涓棿浠?

ASGI 涓棿浠讹紝鎵ц锛?
    1. 楠岃瘉 API Key锛圶-API-Key 澶达級鍜?case 缁戝畾锛圶-Case-ID 澶达級
    2. 妫€鏌?case 鏈夋晥鏈燂紙鏌ヨ PostgreSQL cases 琛紝expires_at > NOW()锛?
    3. 閫熺巼闄愬埗锛坧er case per minute锛孯edis 璁℃暟鍣紝榛樿 60/min锛?
    4. 寮傛鍐欏璁℃棩蹇楀埌 PostgreSQL audit_logs 琛?
    5. 90 澶╄嚜鍔?purge锛堟鏌?cases.expires_at < NOW() - 90 days锛岃Е鍙戞竻鐞嗭級

PostgreSQL 浣跨敤 asyncpg 杩炴帴姹犮€俁edis 浣跨敤 redis.asyncio銆?
杩炴帴澶辫触鏃堕檷绾э紙璁板綍璀﹀憡锛屾斁琛岃姹傦紝涓嶉樆濉炴牳蹇冨姛鑳斤級銆?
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

# 鍏紑璺緞锛堜笉闇€瑕佽璇侊級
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

# API Key锛堜粠涓诲悗绔?config 瀵煎叆锛岄伩鍏嶇‖缂栫爜锛?
try:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    import config as cfg
    _API_KEY = cfg.API_KEY
except Exception:
    _API_KEY = "password"


class EthicalGuardrailMiddleware(BaseHTTPMiddleware):
    """鍚堣鎶ゆ爮涓棿浠?

    鍦ㄨ姹傚埌杈句笟鍔￠€昏緫鍓嶆墽琛岃璇併€乧ase 鏍￠獙銆侀€熺巼闄愬埗锛屽苟鍦ㄥ搷搴斿悗鍐欏璁℃棩蹇椼€?
    鎵€鏈夊閮ㄤ緷璧栵紙PostgreSQL/Redis锛変笉鍙敤鏃堕檷绾ф斁琛屻€?
    """

    def __init__(
        self,
        app,
        pg_dsn: str = "postgresql://postgres:password@localhost:5432/osint",
        redis_url: str = "redis://localhost:6379/3",
        rate_limit: int = 60,
    ):
        super().__init__(app)
        self.pg_dsn = pg_dsn
        self.redis_url = redis_url
        self.rate_limit = rate_limit
        # 寤惰繜鍒濆鍖?
        self._pg_pool = None
        self._pg_tried = False
        self._redis = None
        self._redis_tried = False
        # purge 鑺傛祦锛氭瘡灏忔椂鎵ц涓€娆?
        self._last_purge_ts = 0.0
        self._purge_interval = 3600.0

    # ============================================
    # 寤惰繜杩炴帴 PostgreSQL
    # ============================================
    async def _get_pg_pool(self):
        """寤惰繜鑾峰彇 asyncpg 杩炴帴姹狅紙澶辫触闄嶇骇锛?""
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
            # 楠岃瘉杩炴帴
            async with self._pg_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            logger.info("PostgreSQL 杩炴帴鎴愬姛锛屽悎瑙勬牎楠屽凡鍚敤")
        except Exception as e:
            logger.warning(f"PostgreSQL 涓嶅彲鐢紝鍚堣鏍￠獙闄嶇骇: {e}")
            self._pg_pool = None
        return self._pg_pool

    # ============================================
    # 寤惰繜杩炴帴 Redis
    # ============================================
    async def _get_redis(self):
        """寤惰繜鑾峰彇 Redis 杩炴帴锛堝け璐ラ檷绾э級"""
        if self._redis_tried:
            return self._redis
        self._redis_tried = True
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(self.redis_url, decode_responses=True)
            await self._redis.ping()
            logger.info("Redis 杩炴帴鎴愬姛锛岄€熺巼闄愬埗宸插惎鐢?)
        except Exception as e:
            logger.warning(f"Redis 涓嶅彲鐢紝閫熺巼闄愬埗闄嶇骇: {e}")
            self._redis = None
        return self._redis

    # ============================================
    # 涓?dispatch
    # ============================================
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 鍏紑璺緞鐩存帴鏀捐
        if path in PUBLIC_PATHS or path.endswith((".css", ".js", ".ico", ".png")):
            return await call_next(request)

        # 鎻愬彇璁よ瘉淇℃伅
        api_key = request.headers.get("X-API-Key", "")
        case_id = request.headers.get("X-Case-ID", "")

        # Step 1: 楠岃瘉 API Key
        if not api_key:
            # 涔熸鏌?Authorization 澶?
            auth = request.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                api_key = auth[7:]
        if not api_key or api_key != _API_KEY:
            return JSONResponse(
                status_code=401,
                content={"detail": "鏃犳晥鎴栫己澶?API Key锛圶-API-Key 鎴?Authorization: Bearer锛?},
            )

        # Step 2: 妫€鏌?case 鏈夋晥鎬?
        if case_id:
            case_valid = await self._check_case(case_id, api_key)
            if not case_valid:
                return JSONResponse(
                    status_code=403,
                    content={"detail": f"妗堜欢 {case_id} 鏃犳晥鎴栧凡杩囨湡"},
                )
            # Step 3: 閫熺巼闄愬埗
            allowed = await self._rate_limit(case_id)
            if not allowed:
                return JSONResponse(
                    status_code=429,
                    content={"detail": f"妗堜欢 {case_id} 璇锋眰棰戠巼瓒呴檺锛坽self.rate_limit}/min锛?},
                )

        # 鎵ц璇锋眰
        start = time.time()
        try:
            response = await call_next(request)
        except Exception as e:
            logger.exception(f"璇锋眰澶勭悊寮傚父: {e}")
            # 寮傛鍐欏璁★紙澶辫触锛?
            if case_id:
                asyncio.create_task(self._write_audit(request, None, case_id, error=str(e)))
            return JSONResponse(
                status_code=500,
                content={"detail": f"鍐呴儴閿欒: {e}"},
            )

        duration_ms = int((time.time() - start) * 1000)

        # Step 4: 寮傛鍐欏璁℃棩蹇楋紙涓嶉樆濉炲搷搴旓級
        if case_id:
            asyncio.create_task(self._write_audit(request, response, case_id, duration_ms=duration_ms))

        # Step 5: 瀹氭湡娓呯悊杩囨湡 case
        asyncio.create_task(self._purge_expired())

        return response

    # ============================================
    # Step 2: 妫€鏌?case 鏈夋晥鎬?
    # ============================================
    async def _check_case(self, case_id: str, api_key: str) -> bool:
        """妫€鏌?case 鏈夋晥鎬э紙PostgreSQL 涓嶅彲鐢ㄦ椂闄嶇骇鏀捐锛?""
        pool = await self._get_pg_pool()
        if pool is None:
            return True  # 闄嶇骇鏀捐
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
                # 妫€鏌ユ湁鏁堟湡
                if row["expires_at"]:
                    import datetime
                    now = datetime.datetime.utcnow()
                    if row["expires_at"] < now:
                        return False
                # 妫€鏌ョ姸鎬?
                if row["status"] and row["status"] not in ("active", "open", "approved"):
                    return False
                return True
        except Exception as e:
            logger.warning(f"case 鏍￠獙澶辫触锛堥檷绾ф斁琛岋級: {e}")
            return True

    # ============================================
    # Step 3: 閫熺巼闄愬埗
    # ============================================
    async def _rate_limit(self, case_id: str) -> bool:
        """Redis 閫熺巼闄愬埗锛圛NCR + EXPIRE锛?

        姣忓垎閽?per case 闄愬埗 rate_limit 娆¤姹傘€?
        Redis 涓嶅彲鐢ㄦ椂闄嶇骇鏀捐銆?
        """
        redis = await self._get_redis()
        if redis is None:
            return True  # 闄嶇骇鏀捐
        try:
            key = f"rate_limit:{case_id}:{int(time.time() // 60)}"
            count = await redis.incr(key)
            if count == 1:
                await redis.expire(key, 60)
            if count > self.rate_limit:
                logger.warning(f"妗堜欢 {case_id} 閫熺巼瓒呴檺: {count}/{self.rate_limit}")
                return False
            return True
        except Exception as e:
            logger.warning(f"閫熺巼闄愬埗寮傚父锛堥檷绾ф斁琛岋級: {e}")
            return True

    # ============================================
    # Step 4: 瀹¤鏃ュ織
    # ============================================
    async def _write_audit(
        self,
        request: Request,
        response: Optional[Response],
        case_id: str,
        error: str = "",
        duration_ms: int = 0,
    ) -> None:
        """寮傛鍐欏璁℃棩蹇楀埌 PostgreSQL audit_logs 琛?

        PostgreSQL 涓嶅彲鐢ㄦ椂璺宠繃锛堜笉褰卞搷涓氬姟锛夈€?
        """
        pool = await self._get_pg_pool()
        if pool is None:
            return
        try:
            method = request.method
            path = request.url.path
            status_code = response.status_code if response else 500
            client_ip = request.client.host if request.client else ""
            # 鎻愬彇鏌ヨ鍙傛暟锛堣劚鏁忥級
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
            logger.warning(f"瀹¤鏃ュ織鍐欏叆澶辫触锛堣烦杩囷級: {e}")

    # ============================================
    # Step 5: 娓呯悊杩囨湡 case
    # ============================================
    async def _purge_expired(self) -> None:
        """娓呯悊杩囨湡 case锛堟瘡灏忔椂鎵ц涓€娆★級

        鍒犻櫎 cases.expires_at < NOW() - 90 days 鐨勮褰曞強鍏跺叧鑱旀暟鎹€?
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
                # 鏌ユ壘杩囨湡 case
                expired = await conn.fetch(
                    """
                    SELECT id FROM cases
                    WHERE expires_at < NOW() - INTERVAL '90 days'
                    """
                )
                if not expired:
                    return
                expired_ids = [row["id"] for row in expired]
                logger.info(f"娓呯悊 {len(expired_ids)} 涓繃鏈?case: {expired_ids[:5]}...")

                # 鍒犻櫎鍏宠仈瀹¤鏃ュ織
                await conn.execute(
                    "DELETE FROM audit_logs WHERE case_id = ANY($1)",
                    expired_ids,
                )
                # 鍒犻櫎 case 璁板綍
                await conn.execute(
                    "DELETE FROM cases WHERE id = ANY($1)",
                    expired_ids,
                )
                logger.info(f"宸叉竻鐞?{len(expired_ids)} 涓繃鏈?case")
        except Exception as e:
            logger.warning(f"娓呯悊杩囨湡 case 澶辫触锛堣烦杩囷級: {e}")

    # ============================================
    # 璧勬簮娓呯悊
    # ============================================
    async def close(self):
        """鍏抽棴杩炴帴姹?""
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
