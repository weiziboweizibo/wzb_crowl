"""记忆系统模块（服务器端）

基于 ChromaDB + bge-m3 嵌入模型：
- 向量存储：ChromaDB 持久化到 data/memory_db/
- 嵌入模型：BAAI/bge-m3，从 data/embedding_model/ 加载
- 记忆管理：检索、去重、格式化、批量同步

接口（router.py）：
  GET    /memory/stats       — 统计
  GET    /memory/list        — 列出
  POST   /memory/add         — 添加单条
  POST   /memory/search      — 搜索
  POST   /memory/sync         — 批量同步（接收客户端）
  DELETE /memory/clear       — 清空
  DELETE /memory/clear-all   — 清空全部
"""
from .memory_manager import memory_manager
from .vector_store import vector_store
from .embedding_helper import embedding_helper

__all__ = ["memory_manager", "vector_store", "embedding_helper"]
