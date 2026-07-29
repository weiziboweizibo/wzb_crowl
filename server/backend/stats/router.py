"""代码统计路由（FastAPI APIRouter）

端点：
  GET /stats/code          — 返回缓存的代码统计结果
  GET /stats/code/refresh  — 触发重新统计并返回最新结果
"""
import asyncio

from fastapi import APIRouter, HTTPException

from safety import get_logger
from monitoring.task_tracker import track

logger = get_logger("stats.router")

router = APIRouter()


@router.get("/code")
async def stats_code():
    """返回缓存的代码结构统计结果（快速）。

    缓存由后端启动时后台刷新。如需手动触发重新统计，调用 /stats/code/refresh。
    """
    from .code_stats import get_cached_stats, refresh_stats_cache

    cached = get_cached_stats()
    if cached:
        logger.debug(
            f"[stats/code] 返回缓存: {cached.get('total_files', 0)} 文件, "
            f"age={cached.get('cache_age_seconds', 0)}s"
        )
        return cached

    # 没有缓存时触发一次实时统计
    try:
        logger.info("[stats/code] 无缓存，触发实时统计")
        return await asyncio.to_thread(refresh_stats_cache)
    except Exception as e:
        logger.error(f"[stats/code] 统计失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"代码统计失败: {type(e).__name__}: {str(e)[:200]}",
        )


@router.get("/code/refresh")
async def stats_code_refresh():
    """手动触发代码统计重新统计并更新缓存。"""
    from .code_stats import refresh_stats_cache

    with track("code_stats", "手动重新统计代码"):
        try:
            logger.info("[stats/code/refresh] 手动触发重新统计")
            stats = await asyncio.to_thread(refresh_stats_cache)
            logger.info(
                f"[stats/code/refresh] 统计完成: {stats.get('total_files', 0)} 文件, "
                f"{stats.get('total_lines', 0)} 行"
            )
            return stats
        except Exception as e:
            logger.error(f"[stats/code/refresh] 统计失败: {type(e).__name__}: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"代码统计失败: {type(e).__name__}: {str(e)[:200]}",
            )
