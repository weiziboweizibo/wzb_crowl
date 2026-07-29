"""VL-Agent — Qwen3-VL-8B 多模态视觉推理

执行头像→反向搜→归属页→截图 OCR→再搜的多跳链路。
GPU 通过 gpu_mutex 互斥（与 Writer 32B 错峰）。
"""
import json
import logging
import socket
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from ..services.gpu_mutex import gpu_locked
from ..services.llm_clients import LLMClient

logger = logging.getLogger(__name__)

# VL 模型端口与名称（与 LLMClient.CLIENTS["vl"] 一致）
_VL_PORT = 8008
_VL_MODEL = "qwen3-vl-8b"
_VL_BASE = f"http://localhost:{_VL_PORT}"


class VLAgent:
    """多模态视觉推理 Agent

    使用 Qwen3-VL-8B（GPU, port 8008）执行：
    - 头像内容分析
    - 网页截图 OCR + 线索提取
    - 人脸归属验证
    - 多跳视觉搜索链路

    所有直接使用 GPU 的公开方法通过 @gpu_locked 装饰器获取 GPU 锁。
    内部方法（_impl / _vl_inference）不加锁，由外层装饰器持有锁后调用。
    """

    def __init__(self):
        self.llm = LLMClient()

    # ============================================
    # 内部：直接调用 VL 端点（不加锁，假设锁已由外层持有）
    # ============================================
    async def _vl_inference(
        self,
        image_path_or_url: str,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> str:
        """直接调用 VL 模型（GPU 锁已由外层 @gpu_locked 持有）

        复用 LLMClient 的图片编码逻辑，但绕过其内部 GPU 锁以避免双重加锁。
        """
        if not self._check_vl_available():
            logger.warning("VL 模型不可用")
            return ""

        image_b64 = await self.llm._encode_image(image_path_or_url)
        if not image_b64:
            logger.warning(f"VL 图片编码失败: {image_path_or_url}")
            return ""

        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_b64}"
                        },
                    },
                ],
            }
        ]
        payload = {
            "model": _VL_MODEL,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(300.0)
            ) as client:
                resp = await client.post(
                    f"{_VL_BASE}/v1/chat/completions", json=payload
                )
                if resp.status_code != 200:
                    logger.warning(f"VL 模型返回 {resp.status_code}")
                    return ""
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.warning(f"VL 推理异常: {e}")
            return ""

    def _check_vl_available(self) -> bool:
        """检查 VL 模型端口是否可连接"""
        try:
            with socket.create_connection(
                ("localhost", _VL_PORT), timeout=3.0
            ) as s:
                s.send(b"")
            return True
        except (ConnectionRefusedError, TimeoutError, OSError):
            return False

    # ============================================
    # 内部实现（不加锁，由公开方法的外层 @gpu_locked 持有）
    # ============================================
    async def _analyze_avatar_impl(
        self, avatar_url: str, context: str = ""
    ) -> dict:
        """头像分析逻辑（无锁，由外层装饰器持有）"""
        prompt = (
            "请分析这张头像图片，提取以下信息：\n"
            "1. 人物外观特征（性别、年龄段、发型、肤色等）\n"
            "2. 场景/背景描述\n"
            "3. 图片中可见的文字（如有）\n"
            "4. 估计的地理位置或文化背景\n"
            "请以 JSON 格式输出："
            '{"description": "...", "estimated_location": "...", "confidence": 0.0-1.0}'
        )
        if context:
            prompt = f"上下文：{context}\n\n{prompt}"

        text = await self._vl_inference(
            avatar_url, prompt, temperature=0.3, max_tokens=1000
        )
        if not text:
            return {
                "description": "",
                "estimated_location": "",
                "confidence": 0.0,
            }

        result = self._extract_json(text)
        if result:
            return {
                "description": result.get("description", text[:200]),
                "estimated_location": result.get("estimated_location", ""),
                "confidence": float(result.get("confidence", 0.5)),
            }
        return {
            "description": text[:500],
            "estimated_location": "",
            "confidence": 0.3,
        }

    async def _analyze_screenshot_impl(
        self, screenshot_path: str, url: str, question: str = ""
    ) -> dict:
        """截图分析逻辑（无锁，由外层装饰器持有）"""
        prompt = (
            f"这是网页 {url} 的截图。请执行：\n"
            "1. OCR 提取页面中所有可见文字\n"
            "2. 从文字中提取 OSINT 线索"
            "（公司名、人名、邮箱、电话、地址、会议名等）\n"
        )
        if question:
            prompt += f"3. 回答问题：{question}\n"
        prompt += (
            "请以 JSON 格式输出："
            '{"text_content": "页面文字", "new_clues": ["线索1", "线索2"], "confidence": 0.0-1.0}'
        )

        text = await self._vl_inference(
            screenshot_path, prompt, temperature=0.3, max_tokens=2000
        )
        if not text:
            return {"text_content": "", "new_clues": [], "confidence": 0.0}

        result = self._extract_json(text)
        if result:
            return {
                "text_content": result.get("text_content", ""),
                "new_clues": result.get("new_clues", []),
                "confidence": float(result.get("confidence", 0.5)),
            }
        return {"text_content": text[:1000], "new_clues": [], "confidence": 0.3}

    # ============================================
    # 公开方法（@gpu_locked 装饰，超时 300s）
    # ============================================
    @gpu_locked(holder="vl_analyze_avatar", timeout=300)
    async def analyze_avatar(
        self, avatar_url: str, context: str = ""
    ) -> dict:
        """分析头像内容（人物特征、场景、文字等）

        Args:
            avatar_url: 头像图片 URL 或本地路径
            context: 额外上下文信息

        Returns:
            {"description": str, "estimated_location": str, "confidence": float}
        """
        return await self._analyze_avatar_impl(avatar_url, context)

    @gpu_locked(holder="vl_analyze_screenshot", timeout=300)
    async def analyze_webpage_screenshot(
        self, screenshot_path: str, url: str, question: str = ""
    ) -> dict:
        """截图 OCR + 图文核验

        提取页面中的新线索（公司/会议/同事名等）。

        Args:
            screenshot_path: 截图文件路径
            url: 截图对应的网页 URL
            question: 特定问题（可选）

        Returns:
            {"text_content": str, "new_clues": list, "confidence": float}
        """
        return await self._analyze_screenshot_impl(
            screenshot_path, url, question
        )

    @gpu_locked(holder="vl_verify_face", timeout=300)
    async def verify_face_attribution(
        self, avatar_url: str, page_url: str
    ) -> dict:
        """验证头像是否属于归属页（同一人）

        下载头像 + 截图归属页 → VL 模型判断是否同一人。

        Args:
            avatar_url: 头像图片 URL
            page_url: 归属页 URL

        Returns:
            {"is_same_person": bool, "confidence": float, "reason": str}
        """
        # 截图归属页
        screenshot_path = await self._take_screenshot(page_url)
        if not screenshot_path:
            return {
                "is_same_person": False,
                "confidence": 0.0,
                "reason": "无法截取归属页",
            }

        # 下载头像到临时文件
        avatar_local = await self._download_to_temp(avatar_url)
        if not avatar_local:
            return {
                "is_same_person": False,
                "confidence": 0.0,
                "reason": "无法下载头像",
            }

        try:
            prompt = (
                "请分析这张图片中的人物面部特征"
                "（五官、脸型、发型、肤色等），以便后续对比。"
                "请以 JSON 格式输出："
                '{"face_features": "...", "confidence": 0.0-1.0}'
            )
            # 分析头像（GPU 锁已由外层持有）
            avatar_analysis = await self._vl_inference(
                avatar_local, prompt, temperature=0.2, max_tokens=800
            )
            # 分析截图
            screenshot_analysis = await self._vl_inference(
                screenshot_path,
                "请分析这张网页截图中出现的人物面部特征。"
                "请以 JSON 格式输出："
                '{"face_features": "...", "person_visible": true/false, "confidence": 0.0-1.0}',
                temperature=0.2,
                max_tokens=800,
            )

            # 综合判断（使用 CPU 模型，避免 GPU 双重加锁）
            prompt2 = (
                f"头像分析：{avatar_analysis}\n\n"
                f"截图分析：{screenshot_analysis}\n\n"
                "请综合判断头像中的人物是否为网页归属人。"
                '输出 JSON：'
                '{"is_same_person": true/false, "confidence": 0.0-1.0, "reason": "..."}'
            )
            final = await self.llm.chat(
                "worker",
                [{"role": "user", "content": prompt2}],
                temperature=0.2,
                max_tokens=500,
            )
            if not final:
                final = avatar_analysis

            result = self._extract_json(final)
            if result:
                return {
                    "is_same_person": bool(
                        result.get("is_same_person", False)
                    ),
                    "confidence": float(result.get("confidence", 0.0)),
                    "reason": result.get("reason", ""),
                }
            return {
                "is_same_person": False,
                "confidence": 0.2,
                "reason": final[:200] if final else "无法判断",
            }
        finally:
            for p in (avatar_local, screenshot_path):
                try:
                    if p and p != avatar_url and Path(p).exists():
                        Path(p).unlink()
                except Exception:
                    pass

    @gpu_locked(holder="vl_multi_hop", timeout=300)
    async def multi_hop_search(
        self, avatar_url: str, initial_findings: list
    ) -> list:
        """VRAG 多跳链路核心

        1. 头像 → 分析内容
        2. SearXNG 图片搜索找到归属页
        3. Playwright 抓取归属页 → 截图
        4. VL 模型截图 OCR + 核验
        5. 提取新线索 → 派发新的 sub-agent

        Args:
            avatar_url: 头像 URL
            initial_findings: 初始发现列表

        Returns:
            新的 OSINTRecord 列表
        """
        from ..services.person_resolver import OSINTRecord

        new_records: list = []

        # Step 1: 分析头像（直接调用 _impl，避免双重加锁）
        avatar_analysis = await self._analyze_avatar_impl(
            avatar_url, context=str(initial_findings[:3])
        )
        if avatar_analysis.get("description"):
            new_records.append(
                OSINTRecord(
                    source="vl_agent",
                    site="avatar_analysis",
                    extra={"analysis": avatar_analysis},
                )
            )

        # Step 2: SearXNG 图片搜索（反向搜索头像特征）
        try:
            from ..tool_wrappers import SearXNGSearchTool

            searxng = SearXNGSearchTool()
            query = avatar_analysis.get("description", "")[:100]
            if query:
                search_res = await searxng.run(
                    query, timeout=60, categories="images", max_results=10
                )
                if isinstance(search_res, dict):
                    for finding in search_res.get("findings", []):
                        new_records.append(
                            OSINTRecord(
                                source="vl_agent",
                                site="reverse_image_search",
                                avatar_url=finding.get("url", ""),
                                extra={"title": finding.get("title", "")},
                            )
                        )
        except Exception as e:
            logger.warning(f"SearXNG 图片搜索失败: {e}")

        # Step 3 & 4: 对找到的页面截图 + OCR
        page_urls = [
            r.extra.get("title", "")
            for r in new_records
            if r.source == "vl_agent"
            and r.site == "reverse_image_search"
        ]
        for page_url in page_urls[:3]:
            if not page_url or not page_url.startswith("http"):
                continue
            screenshot_path = await self._take_screenshot(page_url)
            if not screenshot_path:
                continue
            try:
                ocr_result = await self._analyze_screenshot_impl(
                    screenshot_path, page_url
                )
                if ocr_result.get("new_clues") or ocr_result.get(
                    "text_content"
                ):
                    new_records.append(
                        OSINTRecord(
                            source="vl_agent",
                            site="screenshot_ocr",
                            extra={
                                "url": page_url,
                                "text": ocr_result.get("text_content", ""),
                                "clues": ocr_result.get("new_clues", []),
                            },
                        )
                    )
            finally:
                try:
                    if screenshot_path and Path(screenshot_path).exists():
                        Path(screenshot_path).unlink()
                except Exception:
                    pass

        # Step 5: 从线索中派发新搜索（此处仅记录，实际派发由 Supervisor 编排）
        return new_records

    # ============================================
    # 辅助方法（不使用 GPU，无需加锁）
    # ============================================
    async def _take_screenshot(self, url: str) -> Optional[str]:
        """使用 Playwright async API 截图

        Playwright 不可用时返回 None。
        """
        try:
            from playwright.async_api import async_playwright
        except ImportError:
            logger.warning("Playwright 未安装，跳过截图")
            return None

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        tmp.close()

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(
                    url, timeout=30000, wait_until="domcontentloaded"
                )
                await page.screenshot(path=tmp.name, full_page=False)
                await browser.close()
            return tmp.name
        except Exception as e:
            logger.warning(f"Playwright 截图失败 ({url}): {e}")
            try:
                Path(tmp.name).unlink(missing_ok=True)
            except Exception:
                pass
            return None

    async def _download_to_temp(self, url: str) -> Optional[str]:
        """下载 URL 图片到临时文件"""
        if not url or not url.startswith(("http://", "https://")):
            if url and Path(url).exists():
                return url
            return None

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
        tmp.close()
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0)
            ) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    Path(tmp.name).unlink(missing_ok=True)
                    return None
                Path(tmp.name).write_bytes(resp.content)
            return tmp.name
        except Exception as e:
            logger.warning(f"下载图片失败 ({url}): {e}")
            try:
                Path(tmp.name).unlink(missing_ok=True)
            except Exception:
                pass
            return None

    def _extract_json(self, text: str) -> Optional[dict]:
        """从 LLM 文本中提取 JSON 对象"""
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        if "```" in text:
            parts = text.split("```")
            for i in range(1, len(parts), 2):
                block = parts[i]
                if block.startswith("json"):
                    block = block[4:]
                block = block.strip()
                try:
                    return json.loads(block)
                except json.JSONDecodeError:
                    continue
        first = text.find("{")
        last = text.rfind("}")
        if 0 <= first < last:
            try:
                return json.loads(text[first : last + 1])
            except json.JSONDecodeError:
                pass
        return None
