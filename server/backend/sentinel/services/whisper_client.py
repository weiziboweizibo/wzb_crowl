"""Whisper 客户端

Whisper 服务: http://localhost:8100
功能：音频转文字、语言识别、时间戳
"""
import logging
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


class WhisperClient:
    """Whisper 音频转录客户端

    封装 Whisper 服务的 HTTP API。
    服务端点：
        POST /transcribe  接收音频文件路径或 URL，返回转录文本、语言、时长。
        GET  /health      健康检查。

    服务不可用时优雅降级，返回空结果。
    """

    def __init__(self, base_url: str = "http://localhost:8100"):
        self.base_url = base_url.rstrip("/")
        self._timeout = httpx.Timeout(120.0)  # 音频转录可能较慢

    async def transcribe(
        self, audio_path_or_url: str, language: str = "auto"
    ) -> dict:
        """转录音频文件

        Args:
            audio_path_or_url: 音频文件路径或 URL
            language: 语言代码（auto=自动检测）

        Returns:
            {"text": str, "language": str, "duration": float, "segments": [...]}
        """
        # 判断是 URL 还是本地路径
        if audio_path_or_url.startswith(("http://", "https://")):
            return await self.transcribe_url(audio_path_or_url, language)

        result = {
            "text": "",
            "language": "",
            "duration": 0.0,
            "segments": [],
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                payload: Dict[str, Any] = {"path": audio_path_or_url}
                if language and language != "auto":
                    payload["language"] = language
                resp = await client.post(
                    f"{self.base_url}/transcribe", json=payload
                )
                if resp.status_code != 200:
                    logger.warning(f"Whisper transcribe 返回 {resp.status_code}")
                    return result
                data = resp.json()
                result["text"] = data.get("text", "")
                result["language"] = data.get("language", "")
                result["duration"] = float(data.get("duration", 0.0))
                result["segments"] = data.get("segments", [])
                return result
        except Exception as e:
            logger.warning(f"Whisper 转录失败: {e}")
            return result

    async def transcribe_url(
        self, url: str, language: str = "auto"
    ) -> dict:
        """直接传 URL 给 Whisper 服务处理

        Args:
            url: 音频文件的 URL
            language: 语言代码（auto=自动检测）

        Returns:
            {"text": str, "language": str, "duration": float, "segments": [...]}
        """
        result = {
            "text": "",
            "language": "",
            "duration": 0.0,
            "segments": [],
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                payload: Dict[str, Any] = {"url": url}
                if language and language != "auto":
                    payload["language"] = language
                resp = await client.post(
                    f"{self.base_url}/transcribe", json=payload
                )
                if resp.status_code != 200:
                    logger.warning(f"Whisper transcribe_url 返回 {resp.status_code}")
                    return result
                data = resp.json()
                result["text"] = data.get("text", "")
                result["language"] = data.get("language", "")
                result["duration"] = float(data.get("duration", 0.0))
                result["segments"] = data.get("segments", [])
                return result
        except Exception as e:
            logger.warning(f"Whisper URL 转录失败: {e}")
            return result

    async def get_supported_languages(self) -> list:
        """获取 Whisper 支持的语言列表

        Whisper 服务未暴露 /languages 端点时返回默认列表。
        """
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
                resp = await client.get(f"{self.base_url}/languages")
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, list):
                        return data
                    if isinstance(data, dict):
                        return list(data.keys())
        except Exception as e:
            logger.debug(f"Whisper /languages 不可用: {e}")

        # 降级：返回 Whisper 支持的常见语言
        return [
            "auto", "zh", "en", "ja", "ko", "fr", "de", "es", "ru",
            "ar", "pt", "it", "tr", "vi", "th", "id", "hi",
        ]

    async def health_check(self) -> bool:
        """检查 Whisper 服务是否可用"""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False
