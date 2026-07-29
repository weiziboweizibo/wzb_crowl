"""记忆系统路由（FastAPI APIRouter）

端点：
  GET    /memory/stats        — 获取记忆系统统计
  GET    /memory/list         — 列出所有记忆
  POST   /memory/add          — 添加单条记忆
  POST   /memory/search       — 搜索记忆
  POST   /memory/sync         — 批量同步（接收客户端推送）
  DELETE /memory/clear        — 清空所有记忆
  DELETE /memory/clear-all    — 清空全部（含对话历史）

注：原 main.py 中的 /memory/* 端点已移除，由本路由统一管理。
"""
import asyncio
from typing import List

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from safety import get_logger

logger = get_logger("memory.router")

router = APIRouter()


# ============================================
# 请求模型
# ============================================
class MemoryAddRequest(BaseModel):
    content: str
    type: str = "semantic"
    entities: List[str] = []
    importance: float = 0.5


class MemorySearchRequest(BaseModel):
    query: str
    top_k: int = 5


class MemorySyncRequest(BaseModel):
    memories: List[dict]


# ============================================
# 端点
# ============================================
@router.get("/stats")
async def memory_stats():
    """获取服务器记忆系统统计。"""
    from memory.memory_manager import memory_manager
    try:
        result = await asyncio.to_thread(memory_manager.get_stats)
        logger.info(f"[memory/stats] 统计: {result.get('total_memories', 0)} 条记忆")
        return result
    except Exception as e:
        logger.error(f"[memory/stats] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"获取统计失败: {e}")


@router.get("/list")
async def memory_list(limit: int = 50):
    """列出所有记忆。"""
    from memory.vector_store import vector_store
    try:
        memories = await asyncio.to_thread(vector_store.get_all, limit=limit)
        logger.info(f"[memory/list] 返回 {len(memories)} 条记忆")
        return {"memories": memories, "count": len(memories)}
    except Exception as e:
        logger.error(f"[memory/list] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"列出记忆失败: {e}")


@router.post("/add")
async def memory_add(req: MemoryAddRequest):
    """添加单条记忆到服务器。"""
    from memory.vector_store import vector_store
    try:
        memory_id = await asyncio.to_thread(
            vector_store.add,
            content=req.content,
            memory_type=req.type,
            entities=req.entities,
            importance=req.importance,
            source="api",
        )
        logger.info(
            f"[memory/add] 添加成功: id={memory_id}, type={req.type}, "
            f"content_length={len(req.content)}"
        )
        return {"id": memory_id, "message": "记忆已添加"}
    except Exception as e:
        logger.error(f"[memory/add] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"添加记忆失败: {e}")


@router.post("/search")
async def memory_search(req: MemorySearchRequest):
    """搜索记忆。"""
    from memory.memory_manager import memory_manager
    try:
        results = await asyncio.to_thread(
            memory_manager.search_relevant, req.query, req.top_k
        )
        logger.info(
            f"[memory/search] query='{req.query[:50]}', 返回 {len(results)} 条"
        )
        return {"query": req.query, "results": results}
    except Exception as e:
        logger.error(f"[memory/search] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"搜索记忆失败: {e}")


@router.post("/sync")
async def memory_sync(req: MemorySyncRequest):
    """接收本地端批量同步记忆。"""
    from memory.memory_manager import memory_manager
    try:
        result = await asyncio.to_thread(memory_manager.sync_from_local, req.memories)
        logger.info(
            f"[memory/sync] 同步完成: added={result.get('added', 0)}, "
            f"skipped={result.get('skipped', 0)}"
        )
        return result
    except Exception as e:
        logger.error(f"[memory/sync] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"同步记忆失败: {e}")


@router.delete("/clear")
async def memory_clear():
    """清空服务器所有记忆（ChromaDB）。"""
    from memory.memory_manager import memory_manager
    try:
        await asyncio.to_thread(memory_manager.clear_all)
        logger.info("[memory/clear] 已清空所有记忆")
        return {"message": "服务器记忆已清空"}
    except Exception as e:
        logger.error(f"[memory/clear] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"清空记忆失败: {e}")


@router.delete("/clear-all")
async def memory_clear_all(request: Request):
    """清空全部记忆：长期记忆（ChromaDB）+ 对话历史（PostgreSQL）。

    对话历史按 device_id 清空。
    """
    from memory.memory_manager import memory_manager

    device_id = request.headers.get("X-Device-Id", "default")

    try:
        # 1. 清空长期记忆
        await asyncio.to_thread(memory_manager.clear_all)
        logger.info(f"[memory/clear-all] 长期记忆已清空")

        # 2. 清空对话历史
        from chat.history import clear_history
        deleted = clear_history(device_id)
        logger.info(
            f"[memory/clear-all] 对话历史已清空: device={device_id}, deleted={deleted}"
        )

        return {
            "message": "全部记忆已清空",
            "memory_cleared": True,
            "history_deleted": deleted,
            "device_id": device_id,
        }
    except Exception as e:
        logger.error(f"[memory/clear-all] 失败: {type(e).__name__}: {e}")
        raise HTTPException(status_code=500, detail=f"清空全部失败: {e}")
