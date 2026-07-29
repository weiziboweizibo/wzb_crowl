"""CLIP 客户端

CLIP 服务: http://localhost:8101
功能：图像嵌入、文本嵌入、图文相似度
"""
import logging
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


class CLIPClient:
    """CLIP 图像/文本嵌入客户端

    封装 CLIP 服务的 HTTP API。
    服务端点：
        POST /embed_image  接收图片路径或 URL，返回嵌入向量。
        POST /embed_text   接收文本，返回嵌入向量。
        POST /similarity   接收图片+文本，返回相似度 0-1。
        GET  /health       健康检查。

    服务不可用时优雅降级，返回空结果。
    """

    def __init__(self, base_url: str = "http://localhost:8101"):
        self.base_url = base_url.rstrip("/")
        self._timeout = httpx.Timeout(60.0)

    async def embed_image(
        self, image_path_or_url: str
    ) -> Optional[List[float]]:
        """获取图像嵌入向量

        Args:
            image_path_or_url: 图片本地路径或 URL

        Returns:
            嵌入向量列表（768 维），失败返回 None
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                payload: Dict[str, Any] = {}
                if image_path_or_url.startswith(("http://", "https://")):
                    payload["url"] = image_path_or_url
                else:
                    payload["path"] = image_path_or_url
                resp = await client.post(
                    f"{self.base_url}/embed_image", json=payload
                )
                if resp.status_code != 200:
                    logger.warning(f"CLIP embed_image 返回 {resp.status_code}")
                    return None
                data = resp.json()
                vector = data.get("vector", [])
                return vector if vector else None
        except Exception as e:
            logger.warning(f"CLIP 图像嵌入失败: {e}")
            return None

    async def embed_text(self, text: str) -> Optional[List[float]]:
        """获取文本嵌入向量

        Args:
            text: 要嵌入的文本

        Returns:
            嵌入向量列表（768 维），失败返回 None
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/embed_text",
                    json={"text": text},
                )
                if resp.status_code != 200:
                    logger.warning(f"CLIP embed_text 返回 {resp.status_code}")
                    return None
                data = resp.json()
                vector = data.get("vector", [])
                return vector if vector else None
        except Exception as e:
            logger.warning(f"CLIP 文本嵌入失败: {e}")
            return None

    async def similarity(
        self, image_path_or_url: str, text: str
    ) -> float:
        """计算图文相似度

        Args:
            image_path_or_url: 图片路径或 URL
            text: 对比文本

        Returns:
            0-1 的相似度分数，失败返回 0.0
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                payload: Dict[str, Any] = {"text": text}
                if image_path_or_url.startswith(("http://", "https://")):
                    payload["url"] = image_path_or_url
                else:
                    payload["path"] = image_path_or_url
                resp = await client.post(
                    f"{self.base_url}/similarity", json=payload
                )
                if resp.status_code != 200:
                    logger.warning(f"CLIP similarity 返回 {resp.status_code}")
                    return 0.0
                data = resp.json()
                return float(data.get("similarity", 0.0))
        except Exception as e:
            logger.warning(f"CLIP 相似度计算失败: {e}")
            return 0.0

    async def batch_embed_images(
        self, image_paths: list
    ) -> List[Optional[List[float]]]:
        """批量嵌入图像

        Args:
            image_paths: 图片路径或 URL 列表

        Returns:
            嵌入向量列表（每个元素是一个向量或 None）
        """
        results = []
        for path in image_paths:
            vec = await self.embed_image(path)
            results.append(vec)
        return results

    async def health_check(self) -> bool:
        """检查 CLIP 服务是否可用"""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False
