"""嵌入模型封装：服务器端记忆系统使用。

优先从本地路径加载 BAAI/bge-m3，失败时从 HuggingFace 镜像下载。
懒加载，首次调用 encode() 时才初始化模型。
"""
import os
import threading
import time
from pathlib import Path
from typing import List, Optional

import config as cfg
from safety import get_logger

logger = get_logger("memory.embedding")

os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


class EmbeddingHelper:
    """嵌入模型单例封装"""

    _instance: Optional["EmbeddingHelper"] = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        self._model = None
        self._model_name = cfg.MEMORY_CONFIG["embedding_model"]
        local_dir = cfg.MEMORY_CONFIG.get("local_model_dir", "")
        self._local_path: Optional[Path] = Path(local_dir) if local_dir else None
        self._dim: Optional[int] = None

    @staticmethod
    def _get_model_dim(model) -> int:
        """获取模型嵌入维度（兼容新旧 API）"""
        if hasattr(model, "get_embedding_dimension"):
            return model.get_embedding_dimension()
        return model.get_sentence_embedding_dimension()

    def _ensure_model(self):
        """懒加载嵌入模型：优先本地路径，失败回退在线下载"""
        if self._model is not None:
            return

        from sentence_transformers import SentenceTransformer

        needs_trust_remote = "bge-m3" in self._model_name or "bge" in self._model_name.lower()

        # 第 1 优先级：本地路径
        if self._local_path and self._local_path.exists():
            logger.info(f"[Memory] 从本地加载嵌入模型: {self._local_path}")
            try:
                kwargs = {"device": "cpu"}
                if needs_trust_remote:
                    kwargs["trust_remote_code"] = True
                self._model = SentenceTransformer(str(self._local_path), **kwargs)
                self._dim = self._get_model_dim(self._model)
                logger.info(f"[Memory] 本地嵌入模型加载完成，维度: {self._dim}")
                return
            except Exception as e:
                logger.warning(f"[Memory] 本地模型加载失败: {type(e).__name__}: {e}")

        # 第 2 优先级：在线下载
        logger.info(f"[Memory] 从镜像下载嵌入模型: {self._model_name}")
        try:
            kwargs = {"device": "cpu"}
            if needs_trust_remote:
                kwargs["trust_remote_code"] = True
            self._model = SentenceTransformer(self._model_name, **kwargs)
            self._dim = self._get_model_dim(self._model)
            logger.info(f"[Memory] 嵌入模型下载并加载完成，维度: {self._dim}")
            return
        except Exception as e:
            logger.warning(f"[Memory] 在线下载 {self._model_name} 失败: {type(e).__name__}: {e}")

        # 第 3 优先级：回退模型
        fallback = "BAAI/bge-small-zh-v1.5"
        if self._model_name != fallback:
            logger.warning(f"[Memory] 回退到 {fallback}")
            try:
                self._model = SentenceTransformer(fallback, device="cpu")
                self._dim = self._get_model_dim(self._model)
                logger.info(f"[Memory] 回退模型加载完成，维度: {self._dim}")
                return
            except Exception as e2:
                logger.error(f"[Memory] 回退模型 {fallback} 也加载失败: {e2}")
        raise RuntimeError("嵌入模型加载失败")

    @property
    def dim(self) -> int:
        self._ensure_model()
        return self._dim

    def encode(self, text: str) -> List[float]:
        self._ensure_model()
        embedding = self._model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def encode_batch(self, texts: List[str]) -> List[List[float]]:
        self._ensure_model()
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()


embedding_helper = EmbeddingHelper()
