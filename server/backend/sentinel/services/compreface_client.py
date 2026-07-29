"""CompreFace 客户端

CompreFace REST API: http://localhost:3300
功能：人脸检测、人脸嵌入、人脸搜索（在 collection 中匹配）
"""
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


class CompreFaceClient:
    """CompreFace 人脸识别客户端

    封装 CompreFace REST API，提供人脸检测、嵌入提取、
    人脸添加和人脸搜索功能。API Key 从环境变量 COMPREFACE_API_KEY 读取。
    服务不可用时优雅降级，返回空结果。
    """

    def __init__(
        self,
        base_url: str = "http://localhost:3300",
        api_key: str = "",
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.getenv("COMPREFACE_API_KEY", "")
        self._timeout = httpx.Timeout(30.0)

    async def detect_faces(self, image_path: str) -> list:
        """检测图片中的人脸

        Args:
            image_path: 图片本地路径或 URL

        Returns:
            [{"box": {...}, "confidence": float, "gender": ..., "age": ...}, ...]
        """
        if not self.api_key:
            logger.debug("CompreFace API Key 未配置，跳过人脸检测")
            return []

        img_bytes = await self._read_image(image_path)
        if not img_bytes:
            return []

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/api/v1/detection/detect",
                    headers={"x-api-key": self.api_key},
                    files={"file": ("image.jpg", img_bytes, "image/jpeg")},
                    params={"det_prob_threshold": "0.8"},
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace detect 返回 {resp.status_code}")
                    return []
                data = resp.json()
                result = data.get("result", [])
                faces = []
                for face in result:
                    box = face.get("box", {})
                    faces.append({
                        "box": box,
                        "confidence": face.get("det_prob", face.get("confidence", 0.0)),
                        "gender": face.get("gender", {}).get("value", "")
                        if isinstance(face.get("gender"), dict)
                        else face.get("gender", ""),
                        "age": face.get("age", {}),
                        "landmarks": face.get("landmarks", []),
                    })
                return faces
        except Exception as e:
            logger.warning(f"CompreFace 人脸检测失败: {e}")
            return []

    async def get_face_embed(
        self, image_path_or_url: str
    ) -> Optional[List[float]]:
        """提取人脸嵌入向量

        通过 CompreFace recognition 接口获取人脸信息。
        CompreFace 标准版不直接返回嵌入向量，返回匹配的 subject 信息。

        Args:
            image_path_or_url: 图片路径或 URL

        Returns:
            嵌入向量列表，或匹配信息（不可用时返回 None）
        """
        if not self.api_key:
            logger.debug("CompreFace API Key 未配置，跳过人脸嵌入")
            return None

        img_bytes = await self._read_image(image_path_or_url)
        if not img_bytes:
            return None

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/api/v1/recognition",
                    headers={"x-api-key": self.api_key},
                    files={"file": ("image.jpg", img_bytes, "image/jpeg")},
                    params={"det_prob_threshold": "0.8"},
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace recognition 返回 {resp.status_code}")
                    return None
                data = resp.json()
                result = data.get("result", [])
                if not result:
                    return None
                # 返回第一个人脸的 subject 匹配信息
                subjects = result[0].get("subjects", [])
                if subjects:
                    return {
                        "matched_subject": subjects[0].get("subject"),
                        "similarity": subjects[0].get("similarity", 0.0),
                    }
                # 无人脸匹配，返回检测信息
                return {"matched_subject": None, "similarity": 0.0}
        except Exception as e:
            logger.warning(f"CompreFace 人脸嵌入失败: {e}")
            return None

    async def add_face(
        self, image_path: str, subject: str = ""
    ) -> dict:
        """添加人脸到 collection

        Args:
            image_path: 图片本地路径
            subject: 人脸 subject 名称（如 person_id）

        Returns:
            {"subject": str, "image_id": str, "success": bool}
        """
        if not self.api_key:
            return {"subject": subject, "image_id": "", "success": False}

        img_bytes = await self._read_image(image_path)
        if not img_bytes:
            return {"subject": subject, "image_id": "", "success": False}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                params = {}
                if subject:
                    params["subject"] = subject
                resp = await client.post(
                    f"{self.base_url}/api/v1/faces",
                    headers={"x-api-key": self.api_key},
                    files={"file": ("image.jpg", img_bytes, "image/jpeg")},
                    params=params,
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace add_face 返回 {resp.status_code}")
                    return {"subject": subject, "image_id": "", "success": False}
                data = resp.json()
                return {
                    "subject": subject,
                    "image_id": data.get("image_id", ""),
                    "success": True,
                }
        except Exception as e:
            logger.warning(f"CompreFace 添加人脸失败: {e}")
            return {"subject": subject, "image_id": "", "success": False}

    async def search_face(
        self,
        image_path_or_url: str,
        collection: str = "public_faces",
        threshold: float = 0.85,
    ) -> list:
        """在已有 collection 中搜索相似人脸

        Args:
            image_path_or_url: 图片路径或 URL
            collection: collection 名称（CompreFace 中对应 namespace）
            threshold: 相似度阈值（0-1）

        Returns:
            [{"subject": str, "similarity": float, "source": str}, ...]
        """
        if not self.api_key:
            logger.debug("CompreFace API Key 未配置，跳过人脸搜索")
            return []

        img_bytes = await self._read_image(image_path_or_url)
        if not img_bytes:
            return []

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/api/v1/recognition",
                    headers={"x-api-key": self.api_key},
                    files={"file": ("image.jpg", img_bytes, "image/jpeg")},
                    params={
                        "det_prob_threshold": "0.8",
                        "limit": "5",
                        "face_plugins": "",
                    },
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace search 返回 {resp.status_code}")
                    return []
                data = resp.json()
                result = data.get("result", [])
                matches = []
                for face in result:
                    subjects = face.get("subjects", [])
                    for subj in subjects:
                        similarity = float(subj.get("similarity", 0.0))
                        if similarity >= threshold:
                            matches.append({
                                "subject": subj.get("subject", ""),
                                "similarity": similarity,
                                "source": collection,
                            })
                # 按相似度降序
                matches.sort(key=lambda x: x["similarity"], reverse=True)
                return matches
        except Exception as e:
            logger.warning(f"CompreFace 人脸搜索失败: {e}")
            return []

    async def list_faces(
        self, collection: str = "public_faces"
    ) -> dict:
        """列出 collection 中的所有人脸

        Args:
            collection: collection 名称

        Returns:
            {"faces": [...], "count": int}
        """
        if not self.api_key:
            return {"faces": [], "count": 0}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(
                    f"{self.base_url}/api/v1/faces",
                    headers={"x-api-key": self.api_key},
                )
                if resp.status_code != 200:
                    logger.warning(f"CompreFace list 返回 {resp.status_code}")
                    return {"faces": [], "count": 0}
                data = resp.json()
                faces = data.get("faces", [])
                return {"faces": faces, "count": len(faces)}
        except Exception as e:
            logger.warning(f"CompreFace 列出人脸失败: {e}")
            return {"faces": [], "count": 0}

    # ============================================
    # 辅助方法
    # ============================================
    async def _read_image(self, image_path_or_url: str) -> Optional[bytes]:
        """读取图片为 bytes（支持本地路径和 URL）"""
        if not image_path_or_url:
            return None
        if image_path_or_url.startswith(("http://", "https://")):
            return await self._download_image(image_path_or_url)
        try:
            p = Path(image_path_or_url)
            if not p.exists():
                logger.warning(f"图片文件不存在: {image_path_or_url}")
                return None
            return p.read_bytes()
        except Exception as e:
            logger.warning(f"读取图片失败: {e}")
            return None

    async def _download_image(self, url: str) -> Optional[bytes]:
        """下载 URL 图片为 bytes"""
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return None
                return resp.content
        except Exception as e:
            logger.warning(f"下载图片失败 ({url}): {e}")
            return None
