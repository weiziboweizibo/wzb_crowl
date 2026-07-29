"""SENTINEL-OSINT 多 LLM 客户端

服务器上运行多个 llama.cpp 实例（不同端口代表不同模型）：
    8005: Qwen3-32B   (GPU, 合成报告)
    8006: Qwen3-14B   (CPU, 规划/反思)
    8007: Qwen3-8B    (CPU, 归纳)
    8008: Qwen3-VL-8B (GPU, 视觉)

GPU 模型（32B/VL）通过 gpu_mutex 互斥。
CPU 模型（14B/8B）可并发。
所有 LLM 不可用时回退到统一后端（localhost:9000）。
"""
import asyncio
import base64
import logging
import socket
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional

import httpx

from .gpu_mutex import get_gpu_mutex

logger = logging.getLogger(__name__)


class LLMClient:
    """多 LLM 客户端

    服务器上运行多个 llama.cpp 实例：
    - 8005: Qwen3-32B (GPU, 合成报告)
    - 8006: Qwen3-14B (CPU, 规划/反思)
    - 8007: Qwen3-8B (CPU, 归纳)
    - 8008: Qwen3-VL-8B (GPU, 视觉)

    GPU 模型（32B/VL）通过 gpu_mutex 互斥。
    CPU 模型（14B/8B）可并发。
    """
    CLIENTS = {
        "writer": {"port": 8005, "model": "qwen3-32b", "gpu": True},
        "supervisor": {"port": 8006, "model": "qwen3-14b", "gpu": False},
        "worker": {"port": 8007, "model": "qwen3-8b", "gpu": False},
        "vl": {"port": 8008, "model": "qwen3-vl-8b", "gpu": True},
    }

    # 统一后端回退地址（主后端代理 LM Studio）
    FALLBACK_BASE = "http://localhost:9000"
    FALLBACK_MODEL = "qwen3.6"
    FALLBACK_API_KEY = "password"

    # 连接超时（秒）
    CONNECT_TIMEOUT = 3.0
    # 请求超时（秒）
    REQUEST_TIMEOUT = 300.0

    def __init__(self):
        self._availability_cache: Dict[str, bool] = {}
        self._cache_ts: Dict[str, float] = {}
        self._cache_ttl = 60.0  # 可用性缓存 60 秒

    def _get_url(self, role: str) -> str:
        """根据角色获取 LLM 服务 URL"""
        client = self.CLIENTS.get(role)
        if client is None:
            raise ValueError(f"未知 LLM 角色: {role}，可选: {list(self.CLIENTS.keys())}")
        return f"http://localhost:{client['port']}"

    def _check_available(self, role: str) -> bool:
        """检查 LLM 是否可用（TCP 连接检查）

        结果缓存 60 秒避免频繁探测。
        """
        import time
        now = time.time()
        # 缓存命中
        if role in self._availability_cache:
            if now - self._cache_ts.get(role, 0) < self._cache_ttl:
                return self._availability_cache[role]

        client = self.CLIENTS.get(role)
        if client is None:
            return False

        port = client["port"]
        ok = False
        try:
            with socket.create_connection(("localhost", port), timeout=self.CONNECT_TIMEOUT) as s:
                s.send(b"")
            ok = True
        except (ConnectionRefusedError, TimeoutError, OSError) as e:
            logger.debug(f"LLM 角色 {role} (port {port}) 不可用: {e}")
            ok = False

        self._availability_cache[role] = ok
        self._cache_ts[role] = now
        return ok

    async def chat(
        self,
        role: str,
        messages: list,
        temperature: float = 0.3,
        max_tokens: int = 2000,
        stream: bool = False,
    ) -> str:
        """调用指定角色的 LLM

        GPU 模型自动获取 gpu_mutex。指定角色不可用时回退到统一后端。
        """
        client_cfg = self.CLIENTS.get(role)
        if client_cfg is None:
            raise ValueError(f"未知 LLM 角色: {role}")

        # GPU 模型需要互斥锁
        if client_cfg["gpu"]:
            mutex = get_gpu_mutex()
            acquired = await mutex.acquire_async(
                holder=f"llm_{role}", timeout=self.REQUEST_TIMEOUT
            )
            if not acquired:
                logger.warning(f"GPU 锁等待超时，回退到统一后端: {role}")
                return await self._fallback_chat(messages, temperature, max_tokens, stream)
            try:
                return await self._do_chat(role, messages, temperature, max_tokens, stream)
            finally:
                await mutex.release_async(holder=f"llm_{role}")
        else:
            # CPU 模型直接调用
            return await self._do_chat(role, messages, temperature, max_tokens, stream)

    async def _do_chat(
        self,
        role: str,
        messages: list,
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> str:
        """实际执行 LLM 调用（指定角色或回退）"""
        # 检查可用性
        if not self._check_available(role):
            logger.info(f"LLM 角色 {role} 不可用，回退到统一后端")
            return await self._fallback_chat(messages, temperature, max_tokens, stream)

        url = f"{self._get_url(role)}/v1/chat/completions"
        client_cfg = self.CLIENTS[role]
        payload = {
            "model": client_cfg["model"],
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,  # 非流式获取完整结果
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.REQUEST_TIMEOUT)
            ) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code != 200:
                    logger.warning(
                        f"LLM {role} 返回 {resp.status_code}，回退到统一后端"
                    )
                    return await self._fallback_chat(
                        messages, temperature, max_tokens, stream
                    )
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"LLM {role} 调用异常: {e}，回退到统一后端")
            # 标记不可用
            self._availability_cache[role] = False
            import time
            self._cache_ts[role] = time.time()
            return await self._fallback_chat(messages, temperature, max_tokens, stream)

    async def _fallback_chat(
        self,
        messages: list,
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> str:
        """回退到统一后端（localhost:9000 代理 LM Studio）"""
        payload = {
            "model": self.FALLBACK_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.REQUEST_TIMEOUT)
            ) as client:
                resp = await client.post(
                    f"{self.FALLBACK_BASE}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.FALLBACK_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                if resp.status_code != 200:
                    logger.error(f"统一后端回失败: {resp.status_code}")
                    return ""
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"统一后端回退异常: {e}")
            return ""

    async def chat_stream(
        self,
        role: str,
        messages: list,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> AsyncGenerator[str, None]:
        """流式调用 LLM，逐 token 返回"""
        client_cfg = self.CLIENTS.get(role)
        if client_cfg is None:
            raise ValueError(f"未知 LLM 角色: {role}")

        # GPU 模型需要锁
        acquired = False
        if client_cfg["gpu"]:
            mutex = get_gpu_mutex()
            acquired = await mutex.acquire_async(
                holder=f"llm_stream_{role}", timeout=self.REQUEST_TIMEOUT
            )
            if not acquired:
                logger.warning(f"GPU 锁等待超时，流式回退到统一后端: {role}")
                async for chunk in self._fallback_stream(
                    messages, temperature, max_tokens
                ):
                    yield chunk
                return

        try:
            if not self._check_available(role):
                async for chunk in self._fallback_stream(
                    messages, temperature, max_tokens
                ):
                    yield chunk
                return

            url = f"{self._get_url(role)}/v1/chat/completions"
            payload = {
                "model": client_cfg["model"],
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": True,
            }
            try:
                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(self.REQUEST_TIMEOUT)
                ) as client:
                    async with client.stream(
                        "POST", url, json=payload
                    ) as resp:
                        if resp.status_code != 200:
                            async for chunk in self._fallback_stream(
                                messages, temperature, max_tokens
                            ):
                                yield chunk
                            return
                        async for line in resp.aiter_lines():
                            if line.startswith("data: "):
                                data_str = line[6:]
                                if data_str.strip() == "[DONE]":
                                    break
                                try:
                                    import json
                                    chunk_data = json.loads(data_str)
                                    delta = chunk_data["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        yield content
                                except (json.JSONDecodeError, KeyError, IndexError):
                                    continue
            except Exception as e:
                logger.warning(f"LLM {role} 流式调用异常: {e}，回退")
                async for chunk in self._fallback_stream(
                    messages, temperature, max_tokens
                ):
                    yield chunk
        finally:
            if acquired:
                await get_gpu_mutex().release_async(holder=f"llm_stream_{role}")

    async def _fallback_stream(
        self,
        messages: list,
        temperature: float,
        max_tokens: int,
    ) -> AsyncGenerator[str, None]:
        """流式回退到统一后端"""
        import json
        payload = {
            "model": self.FALLBACK_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.REQUEST_TIMEOUT)
            ) as client:
                async with client.stream(
                    "POST",
                    f"{self.FALLBACK_BASE}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.FALLBACK_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                ) as resp:
                    if resp.status_code != 200:
                        return
                    async for line in resp.aiter_lines():
                        if line.startswith("data: "):
                            data_str = line[6:]
                            if data_str.strip() == "[DONE]":
                                break
                            try:
                                chunk_data = json.loads(data_str)
                                delta = chunk_data["choices"][0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    yield content
                            except (json.JSONDecodeError, KeyError, IndexError):
                                continue
        except Exception as e:
            logger.error(f"统一后端流式回退异常: {e}")

    async def vision_chat(
        self,
        role: str,
        messages: list,
        image_path_or_url: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> str:
        """视觉模型调用（发送图片）

        将图片编码为 base64 发送给 VL 模型。role 通常为 "vl"。
        """
        client_cfg = self.CLIENTS.get(role)
        if client_cfg is None:
            raise ValueError(f"未知 LLM 角色: {role}")
        if not client_cfg.get("gpu"):
            logger.warning(f"角色 {role} 不是 GPU 视觉模型，但仍尝试调用")

        # 读取图片并编码 base64
        image_b64 = await self._encode_image(image_path_or_url)
        if image_b64 is None:
            logger.error(f"无法读取图片: {image_path_or_url}")
            return ""

        # GPU 模型需要锁
        mutex = get_gpu_mutex()
        acquired = await mutex.acquire_async(
            holder=f"llm_vision_{role}", timeout=self.REQUEST_TIMEOUT
        )
        if not acquired:
            logger.warning(f"GPU 锁等待超时，视觉调用失败: {role}")
            return ""

        try:
            if not self._check_available(role):
                logger.warning(f"VL 模型 {role} 不可用")
                return ""

            url = f"{self._get_url(role)}/v1/chat/completions"
            # 构造包含图片的消息
            vision_messages = self._build_vision_messages(messages, image_b64)
            payload = {
                "model": client_cfg["model"],
                "messages": vision_messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
            }
            try:
                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(self.REQUEST_TIMEOUT)
                ) as client:
                    resp = await client.post(url, json=payload)
                    if resp.status_code != 200:
                        logger.warning(f"VL 模型 {role} 返回 {resp.status_code}")
                        return ""
                    data = resp.json()
                    return data["choices"][0]["message"]["content"]
            except Exception as e:
                logger.warning(f"VL 模型 {role} 调用异常: {e}")
                return ""
        finally:
            await mutex.release_async(holder=f"llm_vision_{role}")

    async def _encode_image(self, image_path_or_url: str) -> Optional[str]:
        """将图片编码为 base64

        支持本地文件路径和 HTTP URL。
        """
        try:
            if image_path_or_url.startswith(("http://", "https://")):
                async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
                    resp = await client.get(image_path_or_url)
                    if resp.status_code != 200:
                        return None
                    img_bytes = resp.content
            else:
                p = Path(image_path_or_url)
                if not p.exists():
                    return None
                img_bytes = p.read_bytes()
            return base64.b64encode(img_bytes).decode("utf-8")
        except Exception as e:
            logger.warning(f"图片编码失败: {e}")
            return None

    def _build_vision_messages(
        self, messages: list, image_b64: str
    ) -> list:
        """构造包含图片的消息列表（OpenAI Vision 格式）"""
        result = []
        for msg in messages:
            if msg.get("role") == "user":
                result.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": msg.get("content", "")},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                })
            else:
                result.append(msg)
        return result


# ============================================
# 全局单例
# ============================================
_llm_client: LLMClient = None


def get_llm_client() -> LLMClient:
    """获取全局 LLM 客户端单例"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
