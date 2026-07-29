"""服务器端记忆管理器：提供检索、去重、格式化和同步支持。"""
import threading
from typing import List, Dict, Optional

import config as cfg
from safety import get_logger
from .vector_store import vector_store
from .embedding_helper import embedding_helper

logger = get_logger("memory.manager")


class MemoryManager:
    _instance: Optional["MemoryManager"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        self._enabled = cfg.MEMORY_CONFIG["enabled"]

    @property
    def enabled(self) -> bool:
        return self._enabled

    def search_relevant(self, query: str, top_k: int = None) -> List[Dict]:
        if not self._enabled:
            return []
        try:
            top_k = top_k or cfg.MEMORY_CONFIG["retrieval_top_k"]
            results = vector_store.query(query_text=query, top_k=top_k)
            weights = cfg.MEMORY_CONFIG.get("type_weights", {})
            for m in results:
                m["weighted_score"] = m["similarity"] * weights.get(m["type"], 1.0)
            results.sort(key=lambda x: x["weighted_score"], reverse=True)
            return results
        except Exception as e:
            logger.warning(f"[Memory] 检索失败: {type(e).__name__}: {e}")
            return []

    def format_memories_for_context(self, memories: List[Dict]) -> str:
        if not memories:
            return ""
        max_chars = cfg.MEMORY_CONFIG["max_context_tokens"] * 4
        lines = []
        current_chars = 0
        for m in memories:
            type_label = {
                "semantic": "关于主人的事实",
                "episodic": "过往经历",
                "summary": "对话摘要"
            }.get(m["type"], "记忆")
            line = f"- [{type_label}] {m['content']}"
            if m.get("timestamp"):
                line = f"[{m['timestamp']}] {line}"
            if current_chars + len(line) > max_chars:
                break
            lines.append(line)
            current_chars += len(line)
        if not lines:
            return ""
        return "\n## 相关记忆（从长期记忆中检索）\n\n" + "\n".join(lines) + "\n"

    def get_memory_context(self, user_message: str) -> str:
        if not self._enabled:
            return ""
        memories = self.search_relevant(user_message)
        return self.format_memories_for_context(memories)

    def deduplicated_add(self, content: str, memory_type: str = "episodic",
                         entities: List[str] = None, importance: float = 0.5,
                         source: str = "sync") -> Optional[str]:
        """带服务器端去重的添加，返回 id 或 None（重复）。"""
        if not self._enabled:
            return None
        existing = vector_store.find_similar(
            content, threshold=cfg.MEMORY_CONFIG["dedup_threshold"]
        )
        if existing:
            return None
        return vector_store.add(
            content=content,
            memory_type=memory_type,
            entities=entities,
            importance=importance,
            source=source,
        )

    def sync_from_local(self, memories: List[Dict]) -> dict:
        """接收本地端同步的记忆批量数据。"""
        if not self._enabled:
            return {"added": 0, "skipped": len(memories), "reason": "disabled"}

        added = 0
        skipped = 0
        ids = []
        to_add = []

        for m in memories:
            content = m.get("content", "").strip()
            if not content or len(content) < 5:
                skipped += 1
                continue
            existing = vector_store.find_similar(
                content, threshold=cfg.MEMORY_CONFIG["dedup_threshold"]
            )
            if existing:
                skipped += 1
                continue
            to_add.append(m)

        if to_add:
            ids = vector_store.add_batch(to_add)
            added = len(ids)

        return {"added": added, "skipped": skipped, "ids": ids}

    def get_stats(self) -> Dict:
        try:
            total = vector_store.count()
            all_memories = vector_store.get_all(limit=1000)
            by_type = {}
            for m in all_memories:
                t = m["type"]
                by_type[t] = by_type.get(t, 0) + 1
            return {
                "enabled": self._enabled,
                "total_memories": total,
                "by_type": by_type,
                "embedding_model": cfg.MEMORY_CONFIG["embedding_model"],
                "embedding_dim": embedding_helper.dim if self._enabled else 0,
            }
        except Exception as e:
            return {"enabled": self._enabled, "error": str(e), "total_memories": 0}

    def clear_all(self):
        vector_store.delete_all()
        logger.info("[Memory] 已清空所有记忆")


memory_manager = MemoryManager()
