"""API Key 认证中间件

校验请求头中的 X-API-Key 或 Authorization: Bearer <key>
"""
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

from safety import get_logger

logger = get_logger("auth.api_key")

# 不需要认证的路径前缀
PUBLIC_PATHS = ("/docs", "/openapi.json", "/redoc", "/health", "/docs/oauth2-redirect")


class APIKeyMiddleware(BaseHTTPMiddleware):
    """API Key 校验中间件"""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # 公开路径不校验
        if any(path.startswith(p) for p in PUBLIC_PATHS):
            return await call_next(request)

        # WebSocket 连接不在中间件中验证，由各 WebSocket 端点自行处理
        # 避免 BaseHTTPMiddleware 对 WebSocket scope 的兼容性问题
        if path.startswith("/ws/"):
            return await call_next(request)

        # HTTP 请求通过请求头验证
        api_key = request.headers.get("X-API-Key", "")
        if not api_key:
            # 兼容 Authorization: Bearer <key>
            auth = request.headers.get("Authorization", "")
            if auth.startswith("Bearer "):
                api_key = auth[7:]

        if api_key != cfg.API_KEY:
            logger.warning(f"API Key 验证失败: path={path}, key={api_key[:8]}...")
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid or missing API Key"}
            )

        return await call_next(request)


async def require_api_key(request: Request):
    """FastAPI 依赖项：要求请求携带有效的 API Key

    用法：`@router.get("/path", dependencies=[Depends(require_api_key)])`
    """
    api_key = request.headers.get("X-API-Key", "")
    if not api_key:
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            api_key = auth[7:]

    if api_key != cfg.API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing API Key")
    return api_key
