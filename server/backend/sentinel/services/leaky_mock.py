"""Leaky 泄露查询服务（原生 Python 替代 Docker 容器）

替代 ghcr.io/leaky/leaky:latest 镜像，查询 MongoDB 中的 stealer logs 泄露数据。
端口：8002

端点：
    POST /search         查询泄露数据（支持 email/username）
    POST /api/search     兼容 leak_lookup.py 客户端（body: {"email": "...", ...}）
    GET  /api/stats      泄露库统计信息
    GET  /health         健康检查

外部依赖不可用时优雅降级，返回空结果。
可独立运行：python3 leaky_mock.py
"""
import os
import asyncio
import logging
from typing import Any, Dict, List, Optional

from fastapi import FastAPI
from pydantic import BaseModel

# ============================================
# 日志配置
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("leaky")

# ============================================
# 配置（环境变量可覆盖，避免硬编码绝对路径）
# ============================================
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
MONGO_DB = os.getenv("LEAKY_DB", "leaky")
MONGO_COLLECTION = os.getenv("LEAKY_COLLECTION", "stealer_logs")
SERVICE_HOST = os.getenv("LEAKY_HOST", "XXX.XX.XX.XX")
SERVICE_PORT = int(os.getenv("LEAKY_PORT", "8002"))

app = FastAPI(title="Leaky Mock Service", version="1.0.0")

# ============================================
# MongoDB 客户端（懒加载 + 优雅降级）
# ============================================
# 优先使用 motor（异步驱动），未安装则回退 pymongo（在线程池中同步执行）。
_motor_client = None
_pymongo_client = None
_mongo_available: Optional[bool] = None


def _try_import_motor():
    """尝试导入 motor 异步 MongoDB 驱动"""
    global _motor_client
    if _motor_client is not None:
        return _motor_client
    try:
        from motor.motor_asyncio import AsyncIOMotorClient

        _motor_client = AsyncIOMotorClient(MONGO_URL, serverSelectionTimeoutMS=3000)
        logger.info("使用 motor 异步 MongoDB 驱动")
        return _motor_client
    except Exception:
        return None


def _try_import_pymongo():
    """尝试导入 pymongo 同步驱动（回退方案）"""
    global _pymongo_client
    if _pymongo_client is not None:
        return _pymongo_client
    try:
        from pymongo import MongoClient

        _pymongo_client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=3000)
        logger.info("使用 pymongo 同步 MongoDB 驱动（线程池执行）")
        return _pymongo_client
    except Exception:
        return None


# ============================================
# 请求模型
# ============================================
class SearchRequest(BaseModel):
    """Leaky 查询请求

    支持 email/username/domain 参数。
    兼容 leak_lookup.py 客户端直接传递这些字段。
    """

    email: Optional[str] = None
    username: Optional[str] = None
    domain: Optional[str] = None


# ============================================
# 内部方法：查询 MongoDB
# ============================================
def _build_query(email: Optional[str], username: Optional[str], domain: Optional[str]) -> Dict[str, Any]:
    """构建 MongoDB 查询过滤条件"""
    conditions: List[Dict[str, Any]] = []
    if email:
        conditions.append({"email": email})
    if username:
        conditions.append({"username": username})
    if domain:
        # 域名查询：匹配以该域名结尾的邮箱
        conditions.append({"email": {"$regex": f"@{domain}$", "$options": "i"}})

    if not conditions:
        return {}
    if len(conditions) == 1:
        return conditions[0]
    return {"$or": conditions}


async def _query_mongo(
    email: Optional[str], username: Optional[str], domain: Optional[str]
) -> List[Dict[str, Any]]:
    """查询 MongoDB 中的泄露记录，失败返回空列表"""
    query_filter = _build_query(email, username, domain)
    if not query_filter:
        return []

    # 方案 1：motor 异步驱动
    motor_client = _try_import_motor()
    if motor_client is not None:
        try:
            collection = motor_client[MONGO_DB][MONGO_COLLECTION]
            cursor = collection.find(query_filter).limit(100)
            results = []
            async for doc in cursor:
                # 移除 ObjectId（不可 JSON 序列化）
                doc.pop("_id", None)
                results.append(doc)
            return results
        except Exception as e:
            logger.warning("motor 查询失败（降级返回空结果）: %s", e)
            return []

    # 方案 2：pymongo 同步驱动，在线程池中执行避免阻塞事件循环
    pymongo_client = _try_import_pymongo()
    if pymongo_client is not None:
        try:
            return await asyncio.to_thread(_pymongo_sync_query, query_filter)
        except Exception as e:
            logger.warning("pymongo 查询失败（降级返回空结果）: %s", e)
            return []

    # 两个驱动均不可用
    if _mongo_available is None:
        logger.warning("motor/pymongo 均未安装，MongoDB 查询不可用，返回空结果")
    return []


def _pymongo_sync_query(query_filter: Dict[str, Any]) -> List[Dict[str, Any]]:
    """pymongo 同步查询（在线程池中调用）"""
    collection = _pymongo_client[MONGO_DB][MONGO_COLLECTION]
    results = []
    for doc in collection.find(query_filter).limit(100):
        doc.pop("_id", None)
        results.append(doc)
    return results


async def _get_mongo_stats() -> Dict[str, Any]:
    """获取 MongoDB 统计信息，失败返回空统计"""
    motor_client = _try_import_motor()
    if motor_client is not None:
        try:
            collection = motor_client[MONGO_DB][MONGO_COLLECTION]
            count = await collection.count_documents({})
            return {"total": count, "by_breach": {}, "source": "leaky"}
        except Exception as e:
            logger.warning("motor 统计查询失败: %s", e)
            return {"total": 0, "by_breach": {}}

    pymongo_client = _try_import_pymongo()
    if pymongo_client is not None:
        try:
            return await asyncio.to_thread(_pymongo_sync_stats)
        except Exception as e:
            logger.warning("pymongo 统计查询失败: %s", e)
            return {"total": 0, "by_breach": {}}

    return {"total": 0, "by_breach": {}}


def _pymongo_sync_stats() -> Dict[str, Any]:
    """pymongo 同步统计（在线程池中调用）"""
    collection = _pymongo_client[MONGO_DB][MONGO_COLLECTION]
    count = collection.count_documents({})
    return {"total": count, "by_breach": {}, "source": "leaky"}


# ============================================
# API 端点
# ============================================
@app.post("/search")
async def search(req: SearchRequest):
    """查询泄露数据（主端点）

    返回 {"results": [...], "count": N}
    MongoDB 不可用时返回空结果。
    """
    results = await _query_mongo(req.email, req.username, req.domain)
    return {"results": results, "count": len(results)}


@app.post("/api/search")
async def api_search(req: SearchRequest):
    """兼容 leak_lookup.py 客户端的查询端点

    客户端调用形式：POST /api/search {"email": "...", "username": "...", "domain": "..."}
    返回字段兼容 results/logs/items。
    """
    results = await _query_mongo(req.email, req.username, req.domain)
    return {"results": results, "logs": results, "items": results, "count": len(results)}


@app.get("/api/stats")
async def api_stats():
    """泄露库统计信息"""
    return await _get_mongo_stats()


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok", "service": "leaky", "mongo_url": MONGO_URL}


@app.get("/")
async def root():
    """根路径信息"""
    return {
        "service": "Leaky Mock",
        "endpoints": ["/search", "/api/search", "/api/stats", "/health"],
    }


# ============================================
# 独立运行入口
# ============================================
if __name__ == "__main__":
    import uvicorn

    logger.info("启动 Leaky Mock 服务: %s:%d (Mongo=%s)", SERVICE_HOST, SERVICE_PORT, MONGO_URL)
    uvicorn.run(app, host=SERVICE_HOST, port=SERVICE_PORT, log_level="info")
