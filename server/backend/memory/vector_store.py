"""ChromaDB 向量存储封装：服务器端记忆系统。"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

import config as cfg
from safety import get_logger
from .embedding_helper import embedding_helper

logger = get_logger("memory.vector_store")


class VectorStore:
    """ChromaDB 向量存储"""

    def __init__(self):
        self._client = None
        self._collection = None
        self._db_path = cfg.MEMORY_CONFIG["db_dir"]

    def _ensure_db(self):
        if self._client is not None:
            return
        logger.info(f"[Memory] 初始化 ChromaDB: {self._db_path}")
        import chromadb
        from chromadb.config import Settings

        Path(self._db_path).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=self._db_path,
            settings=Settings(anonymized_telemetry=False)
        )
        self._collection = self._client.get_or_create_collection(
            name="memories",
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"[Memory] ChromaDB 就绪，当前记忆数: {self._collection.count()}")

    def add(
        self,
        content: str,
        memory_type: str = "episodic",
        entities: Optional[List[str]] = None,
        importance: float = 0.5,
        source: str = "sync",
        timestamp: Optional[str] = None
    ) -> str:
        self._ensure_db()
        doc_id = uuid.uuid4().hex
        embedding = embedding_helper.encode(content)

        metadata = {
            "type": memory_type,
            "content": content[:2000],
            "timestamp": timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "entities": ",".join(entities) if entities else "",
            "importance": importance,
            "source": source
        }

        self._collection.add(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[metadata]
        )
        return doc_id

    def add_batch(self, memories: List[Dict]) -> List[str]:
        """批量添加记忆，用于接收本地同步数据。"""
        self._ensure_db()
        if not memories:
            return []

        ids = [m.get("id") or uuid.uuid4().hex for m in memories]
        embeddings = embedding_helper.encode_batch([m["content"] for m in memories])
        documents = [m["content"] for m in memories]
        metadatas = []
        for m in memories:
            metadatas.append({
                "type": m.get("type", "episodic"),
                "content": m["content"][:2000],
                "timestamp": m.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "entities": ",".join(m.get("entities", [])) if m.get("entities") else "",
                "importance": float(m.get("importance", 0.5)),
                "source": m.get("source", "sync"),
            })

        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas
        )
        return ids

    def query(
        self,
        query_text: str,
        top_k: int = 5,
        memory_type: Optional[str] = None
    ) -> List[Dict]:
        self._ensure_db()
        if self._collection.count() == 0:
            return []

        query_embedding = embedding_helper.encode(query_text)
        where_filter = {"type": memory_type} if memory_type else None

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count()),
            where=where_filter,
            include=["metadatas", "distances", "documents"]
        )

        memories = []
        if results and results.get("metadatas"):
            ids = results.get("ids", [[]])[0]
            documents = results.get("documents", [[]])[0]
            for idx, (meta, dist) in enumerate(zip(
                results["metadatas"][0],
                results["distances"][0]
            )):
                memories.append({
                    "id": ids[idx] if idx < len(ids) else "",
                    "content": documents[idx] if idx < len(documents) else meta.get("content", ""),
                    "type": meta.get("type", "episodic"),
                    "timestamp": meta.get("timestamp", ""),
                    "entities": [e for e in meta.get("entities", "").split(",") if e],
                    "importance": meta.get("importance", 0.5),
                    "distance": dist,
                    "similarity": 1.0 - dist,
                })
        return memories

    def find_similar(self, content: str, threshold: float = 0.85) -> Optional[Dict]:
        self._ensure_db()
        if self._collection.count() == 0:
            return None
        results = self.query(content, top_k=1)
        if results and results[0]["similarity"] >= threshold:
            return results[0]
        return None

    def count(self) -> int:
        self._ensure_db()
        return self._collection.count()

    def get_all(self, limit: int = 100) -> List[Dict]:
        self._ensure_db()
        if self._collection.count() == 0:
            return []
        all_data = self._collection.get(limit=limit, include=["metadatas"])
        memories = []
        for meta in all_data.get("metadatas", []):
            memories.append({
                "content": meta.get("content", ""),
                "type": meta.get("type", "episodic"),
                "timestamp": meta.get("timestamp", ""),
                "entities": [e for e in meta.get("entities", "").split(",") if e],
                "importance": meta.get("importance", 0.5),
                "source": meta.get("source", ""),
            })
        memories.sort(key=lambda x: x["timestamp"], reverse=True)
        return memories

    def delete_all(self):
        self._ensure_db()
        self._client.delete_collection("memories")
        self._collection = self._client.get_or_create_collection(
            name="memories",
            metadata={"hnsw:space": "cosine"}
        )


vector_store = VectorStore()
