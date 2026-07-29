"""网络搜索路由（FastAPI APIRouter）

端点：
  GET  /search          — 搜索（query 参数）
  GET  /search/health   — SearXNG 健康检查
  POST /search          — 搜索（JSON body）
  POST /search/deep     — 深度搜索（复用主模型 qwen3.6，通过独立 messages 数组实现上下文隔离）
"""
import asyncio
from typing import Optional, List

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from safety import get_logger
from .searxng_client import get_searxng_client

logger = get_logger("search.router")

router = APIRouter()


# ============================================
# 请求模型
# ============================================
class SearchRequest(BaseModel):
    query: str
    categories: str = "general"
    language: str = "zh-CN"
    time_range: str = ""
    max_results: int = 32
    exclude_urls: Optional[List[str]] = None


class DeepSearchRequest(BaseModel):
    query: str
    language: str = "zh-CN"
    max_rounds: int = 8
    results_per_search: int = 32


# ============================================
# 端点
# ============================================
@router.get("")
@router.get("/")
async def search_get(
    q: str,
    categories: str = "general",
    language: str = "zh-CN",
    time_range: str = "",
    max_results: int = 32,
):
    """通过 query 参数搜索。"""
    return await _do_search(q, categories, language, time_range, max_results, None)


@router.post("")
@router.post("/", include_in_schema=False)
async def search_post(req: SearchRequest):
    """通过 JSON body 搜索。"""
    exclude_set = set(req.exclude_urls) if req.exclude_urls else None
    return await _do_search(
        req.query, req.categories, req.language, req.time_range,
        req.max_results, exclude_set
    )


async def _do_search(
    query: str,
    categories: str,
    language: str,
    time_range: str,
    max_results: int,
    exclude_urls: Optional[set] = None,
):
    """执行搜索。"""
    if not query:
        raise HTTPException(status_code=400, detail="query 不能为空")

    try:
        client = get_searxng_client()
        result = await asyncio.to_thread(
            client.search,
            query,
            categories,
            language,
            time_range,
            max_results,
            exclude_urls,
        )
        if "error" in result:
            logger.warning(f"[search] 搜索失败: {result['error']}")
            raise HTTPException(status_code=502, detail=result["error"])
        logger.info(
            f"[search] 搜索完成: query='{query}', 返回 {result.get('result_count', 0)} 条"
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[search] 搜索异常: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"搜索失败: {type(e).__name__}: {str(e)[:200]}",
        )


@router.post("/deep")
async def search_deep(req: DeepSearchRequest):
    """深度搜索：复用主模型（qwen3.6）编排多次搜索并生成报告。

    上下文隔离机制：
      - 通过独立 messages 数组与主对话隔离，不共享历史
      - 主模型在主对话中看到的是 deep_search 返回的最终报告

    流程：
      1. 将用户查询交给主模型（独立 messages 数组）
      2. 主模型通过工具调用循环执行多次 web_search
      3. 每次搜索排除本轮已搜过的 URL（不重复）
      4. 当主模型认为信息充足时，写一份报告
      5. 返回报告给调用方
    """
    from .deep_search import get_deep_search_orchestrator

    try:
        orchestrator = get_deep_search_orchestrator()
        result = await asyncio.to_thread(
            orchestrator.deep_search,
            req.query,
            req.language,
            req.max_rounds,
            req.results_per_search,
        )
        if "error" in result:
            logger.warning(f"[search/deep] 深度搜索失败: {result['error']}")
            raise HTTPException(status_code=502, detail=result["error"])
        logger.info(
            f"[search/deep] 深度搜索完成: query='{req.query}', "
            f"轮次={result.get('rounds_used', 0)}, "
            f"URLs={result.get('total_urls', 0)}, "
            f"报告长度={len(result.get('report', ''))}"
        )
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[search/deep] 深度搜索异常: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"深度搜索失败: {type(e).__name__}: {str(e)[:200]}",
        )


@router.get("/health")
async def search_health():
    """SearXNG 健康检查。"""
    try:
        client = get_searxng_client()
        result = await asyncio.to_thread(client.check_health)
        logger.info(f"[search/health] 健康检查: available={result.get('available')}")
        return result
    except Exception as e:
        logger.error(f"[search/health] 失败: {type(e).__name__}: {e}")
        return {
            "available": False,
            "error": f"{type(e).__name__}: {str(e)}",
        }
