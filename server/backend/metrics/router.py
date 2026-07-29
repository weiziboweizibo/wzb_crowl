"""Metrics 路由（FastAPI APIRouter）

端点：
  GET  /metrics/token_speed       — Token 生成速度实时统计
  POST /metrics/token_speed/reset — 重置 Token 速度统计
"""
from fastapi import APIRouter

from safety import get_logger
from .token_speed_tracker import get_token_speed_tracker

logger = get_logger("metrics.router")

router = APIRouter()


@router.get("/token_speed")
async def token_speed():
    """返回所有模型的实时 Token 生成速度统计。"""
    tracker = get_token_speed_tracker()
    stats = tracker.get_stats()
    logger.debug(
        f"[metrics/token_speed] current_speed_wall={stats['global']['current_speed_wall']}, "
        f"active_streams={stats['global']['active_streams']}"
    )
    return stats


@router.post("/token_speed/reset")
async def token_speed_reset():
    """重置 Token 速度统计。"""
    tracker = get_token_speed_tracker()
    tracker.reset()
    logger.info("[metrics/token_speed/reset] Token 速度统计已重置")
    return {"ok": True, "message": "Token 速度统计已重置"}
