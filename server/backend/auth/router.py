"""认证路由

提供 API Key 验证端点
"""
from fastapi import APIRouter, Depends

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

from safety import get_logger
from .api_key import require_api_key

logger = get_logger("auth.router")
router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/verify")
async def verify_api_key(api_key: str = Depends(require_api_key)):
    """验证 API Key 是否有效"""
    logger.info("API Key 验证成功")
    return {"valid": True, "message": "API Key 有效"}
