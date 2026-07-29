"""VRAG Agent — 动态视觉 RAG 多跳搜索

替代朴素 CLIP+caption，使用"粗看 → ROI 放大 → OCR → 融合"三步法。
DAG 替代线性 ctx，截图/文档图用 VRAG 的动态 DAG。
"""
import json
import logging
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from ..services.gpu_mutex import gpu_locked
from ..tool_wrappers import SearXNGSearchTool

logger = logging.getLogger(__name__)


class VRAGAgent:
    """动态视觉 RAG 多跳搜索 Agent

    实现"粗看 → ROI 放大 → OCR → 融合"三步法，替代朴素 CLIP+caption。
    使用 DAG 替代线性上下文，支持递归多跳搜索（最多 3 跳）。

    依赖：
    - VLAgent（Qwen3-VL-8B, port 8008）— 视觉推理
    - CLIPClient（port 8101）— 图像/文本嵌入
    - CompreFaceClient（port 3300）— 人脸检测
    - SearXNGSearchTool — 元搜索
    """

    def __init__(self):
        from .vl_agent import VLAgent
        from ..services.clip_client import CLIPClient
        from ..services.compreface_client import CompreFaceClient

        self.vl_agent = VLAgent()
        self.clip_client = CLIPClient()
        self.compreface_client = CompreFaceClient()
        self.searxng = SearXNGSearchTool()

    # ============================================
    # 第一步：CLIP 粗看
    # ============================================
    async def coarse_view(self, image_path: str) -> dict:
        """第一步：CLIP 粗看，获取图像整体嵌入 + 标签

        调用 CLIP 服务 /embed_image + /similarity（与预设标签对比）。

        Args:
            image_path: 图像路径或 URL

        Returns:
            {"tags": list, "embedding": list, "initial_caption": str}
        """
        result = {"tags": [], "embedding": [], "initial_caption": ""}

        # 获取图像嵌入
        embedding = await self.clip_client.embed_image(image_path)
        if embedding:
            result["embedding"] = embedding

        # 与预设标签对比，获取 top 标签
        candidate_labels = [
            "person",
            "face",
            "document",
            "screenshot",
            "website",
            "logo",
            "text",
            "outdoor",
            "indoor",
            "social media profile",
            "business card",
            "ID card",
        ]
        tags = []
        for label in candidate_labels:
            try:
                sim = await self.clip_client.similarity(image_path, label)
                if sim > 0.2:
                    tags.append({"label": label, "score": round(sim, 4)})
            except Exception as e:
                logger.debug(f"CLIP 相似度查询失败 ({label}): {e}")

        # 按分数排序
        tags.sort(key=lambda x: x["score"], reverse=True)
        result["tags"] = tags[:5]

        # 生成初始 caption（基于标签）
        if tags:
            top_labels = [t["label"] for t in tags[:3]]
            result["initial_caption"] = (
                f"图像包含: {', '.join(top_labels)}"
            )
        else:
            result["initial_caption"] = "无法识别图像内容"

        return result

    # ============================================
    # 第二步：ROI 放大（GPU 锁保护，调用 VL 模型）
    # ============================================
    @gpu_locked(holder="vrag_roi_amplify", timeout=300)
    async def roi_amplify(
        self, image_path: str, coarse_result: dict
    ) -> list:
        """第二步：ROI（Region of Interest）放大

        根据 coarse_view 的标签，裁剪图像关键区域（人脸/文字/Logo）。
        对每个 ROI 调用 VL 模型精细分析。

        Args:
            image_path: 图像路径或 URL
            coarse_result: coarse_view 的返回结果

        Returns:
            [{"region": "face", "content": "...", "confidence": 0.9}, ...]
        """
        roi_results: List[Dict[str, Any]] = []
        tags = [t.get("label", "") for t in coarse_result.get("tags", [])]

        # 下载图像到本地（如果是 URL）
        local_path = await self._ensure_local_image(image_path)
        if not local_path:
            logger.warning("VRAG: 无法获取本地图像，跳过 ROI 放大")
            return roi_results

        is_temp = local_path != image_path

        try:
            # 人脸区域：使用 CompreFace 检测
            if "face" in tags or "person" in tags:
                face_rois = await self._detect_and_crop_faces(local_path)
                for i, face_roi_path in enumerate(face_rois):
                    try:
                        prompt = (
                            "请仔细分析这张人脸裁剪图，描述人物的面部特征、"
                            "表情、年龄范围、可能的身份线索。"
                        )
                        # 直接调用 VL 推理（GPU 锁已由外层持有）
                        text = await self.vl_agent._vl_inference(
                            face_roi_path, prompt,
                            temperature=0.3, max_tokens=800,
                        )
                        roi_results.append({
                            "region": f"face_{i}",
                            "content": text or "（无法分析）",
                            "confidence": 0.8 if text else 0.0,
                        })
                    finally:
                        try:
                            Path(face_roi_path).unlink(missing_ok=True)
                        except Exception:
                            pass

            # 文字区域：简单中心裁剪
            if "text" in tags or "document" in tags or "screenshot" in tags:
                text_rois = self._crop_text_regions(local_path)
                for i, text_roi_path in enumerate(text_rois):
                    try:
                        prompt = (
                            "请对这张图片进行 OCR，提取所有可见文字。"
                            "如果是文档/截图，请保留原始格式。"
                        )
                        text = await self.vl_agent._vl_inference(
                            text_roi_path, prompt,
                            temperature=0.2, max_tokens=1500,
                        )
                        roi_results.append({
                            "region": f"text_{i}",
                            "content": text or "（无文字）",
                            "confidence": 0.7 if text else 0.0,
                        })
                    finally:
                        try:
                            Path(text_roi_path).unlink(missing_ok=True)
                        except Exception:
                            pass

            # Logo 区域：顶部裁剪
            if "logo" in tags:
                logo_roi = self._crop_top_region(local_path, height_ratio=0.25)
                if logo_roi:
                    try:
                        prompt = "请分析这张图片中的 Logo 或品牌标识。"
                        text = await self.vl_agent._vl_inference(
                            logo_roi, prompt,
                            temperature=0.3, max_tokens=500,
                        )
                        roi_results.append({
                            "region": "logo",
                            "content": text or "（无法分析）",
                            "confidence": 0.6 if text else 0.0,
                        })
                    finally:
                        try:
                            Path(logo_roi).unlink(missing_ok=True)
                        except Exception:
                            pass

            # 如果没有特定标签，对整图做一次 VL 分析
            if not roi_results:
                prompt = "请详细分析这张图片的内容，提取所有可见信息。"
                text = await self.vl_agent._vl_inference(
                    local_path, prompt,
                    temperature=0.3, max_tokens=1500,
                )
                if text:
                    roi_results.append({
                        "region": "full_image",
                        "content": text,
                        "confidence": 0.5,
                    })
        finally:
            if is_temp:
                try:
                    Path(local_path).unlink(missing_ok=True)
                except Exception:
                    pass

        return roi_results

    # ============================================
    # 第三步：OCR 融合（GPU 锁保护）
    # ============================================
    @gpu_locked(holder="vrag_ocr_fusion", timeout=300)
    async def ocr_fusion(
        self,
        image_path: str,
        roi_results: list,
        existing_context: str = "",
    ) -> dict:
        """第三步：OCR 融合

        对文字 ROI 用 VL 模型 OCR，融合所有信息生成最终分析。

        Args:
            image_path: 原始图像路径
            roi_results: roi_amplify 的返回结果
            existing_context: 已有上下文信息

        Returns:
            {"full_text": str, "entities": list, "summary": str, "confidence": float}
        """
        result = {
            "full_text": "",
            "entities": [],
            "summary": "",
            "confidence": 0.0,
        }

        # 收集所有 ROI 的文字内容
        all_texts = []
        for roi in roi_results:
            content = roi.get("content", "")
            if content and content != "（无法分析）":
                all_texts.append(f"[{roi.get('region', 'unknown')}]: {content}")

        full_text = "\n\n".join(all_texts)
        result["full_text"] = full_text

        if not full_text:
            return result

        # 使用 CPU 模型进行实体提取和摘要（避免 GPU 双重加锁）
        prompt = (
            "以下是从一张图片中通过多区域 OCR 提取的文字内容。"
            "请执行：\n"
            "1. 提取所有命名实体（人名、公司名、邮箱、电话、地址、URL 等）\n"
            "2. 生成一段简要的内容摘要\n"
            "请以 JSON 格式输出："
            '{"entities": ["实体1", "实体2"], "summary": "摘要内容", "confidence": 0.0-1.0}'
        )
        if existing_context:
            prompt = f"已有上下文：{existing_context}\n\n{prompt}"

        messages = [
            {"role": "system", "content": "你是信息提取和综合分析助手。"},
            {"role": "user", "content": f"{prompt}\n\nOCR 内容：\n{full_text[:4000]}"},
        ]

        try:
            text = await self.vl_agent.llm.chat(
                "worker", messages, temperature=0.3, max_tokens=1000
            )
            if text:
                parsed = self._extract_json(text)
                if parsed:
                    result["entities"] = parsed.get("entities", [])
                    result["summary"] = parsed.get("summary", "")
                    result["confidence"] = float(
                        parsed.get("confidence", 0.5)
                    )
                else:
                    result["summary"] = text[:500]
                    result["confidence"] = 0.3
        except Exception as e:
            logger.warning(f"OCR 融合 LLM 调用失败: {e}")
            result["summary"] = full_text[:500]
            result["confidence"] = 0.2

        return result

    # ============================================
    # 完整 VRAG 多跳搜索
    # ============================================
    async def dynamic_dag_search(
        self, initial_image: str, context: str = ""
    ) -> list:
        """完整 VRAG 多跳搜索

        1. coarse_view 初步分析
        2. roi_amplify 关键区域
        3. ocr_fusion 融合
        4. 从提取的实体派发 SearXNG 搜索
        5. 对搜索结果截图再次 VRAG（递归，最多 3 跳）

        Args:
            initial_image: 初始图像路径或 URL
            context: 初始上下文

        Returns:
            所有跳的发现列表 [{"hop": 1, "findings": [...]}, ...]
        """
        all_hops: List[Dict[str, Any]] = []
        max_hops = 3

        current_image = initial_image
        current_context = context
        searched_entities = set()  # 避免重复搜索

        for hop in range(1, max_hops + 1):
            hop_findings: List[Dict[str, Any]] = []

            # Step 1: 粗看
            coarse = await self.coarse_view(current_image)
            hop_findings.append({"step": "coarse_view", "result": coarse})

            # Step 2: ROI 放大
            roi_results = await self.roi_amplify(current_image, coarse)
            hop_findings.append({"step": "roi_amplify", "result": roi_results})

            # Step 3: OCR 融合
            fusion = await self.ocr_fusion(
                current_image, roi_results, current_context
            )
            hop_findings.append({"step": "ocr_fusion", "result": fusion})

            # Step 4: 从提取的实体派发搜索
            entities = fusion.get("entities", [])
            new_search_results = []

            for entity in entities:
                if entity in searched_entities:
                    continue
                searched_entities.add(entity)

                # SearXNG 搜索实体
                try:
                    search_res = await self.searxng.run(
                        entity, timeout=60, max_results=5
                    )
                    if isinstance(search_res, dict):
                        for finding in search_res.get("findings", []):
                            new_search_results.append({
                                "entity": entity,
                                "title": finding.get("title", ""),
                                "url": finding.get("url", ""),
                                "snippet": finding.get("snippet", ""),
                            })
                except Exception as e:
                    logger.warning(f"SearXNG 搜索实体 '{entity}' 失败: {e}")

            if new_search_results:
                hop_findings.append({
                    "step": "entity_search",
                    "result": new_search_results,
                })

            all_hops.append({"hop": hop, "findings": hop_findings})

            # Step 5: 对搜索结果截图再次 VRAG（递归）
            if hop < max_hops and new_search_results:
                # 找到第一个有图片 URL 的搜索结果作为下一跳的输入
                next_image = None
                for res in new_search_results:
                    url = res.get("url", "")
                    if url and url.startswith("http"):
                        next_image = url
                        break

                if next_image:
                    current_image = next_image
                    current_context = fusion.get("summary", "")
                    continue
                else:
                    break
            else:
                break

        return all_hops

    # ============================================
    # 辅助方法
    # ============================================
    async def _ensure_local_image(self, image_path: str) -> Optional[str]:
        """确保图像为本地文件路径（URL 则下载）"""
        if not image_path:
            return None
        if not image_path.startswith(("http://", "https://")):
            if Path(image_path).exists():
                return image_path
            return None

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
        tmp.close()
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0)
            ) as client:
                resp = await client.get(image_path)
                if resp.status_code != 200:
                    Path(tmp.name).unlink(missing_ok=True)
                    return None
                Path(tmp.name).write_bytes(resp.content)
            return tmp.name
        except Exception as e:
            logger.warning(f"下载图像失败: {e}")
            try:
                Path(tmp.name).unlink(missing_ok=True)
            except Exception:
                pass
            return None

    async def _detect_and_crop_faces(
        self, image_path: str
    ) -> List[str]:
        """使用 CompreFace 检测人脸区域，裁剪为临时文件"""
        face_crops: List[str] = []
        try:
            faces = await self.compreface_client.detect_faces(image_path)
            if not faces:
                return face_crops

            # 用 Pillow 裁剪人脸区域
            try:
                from PIL import Image
            except ImportError:
                logger.warning("Pillow 未安装，跳过人脸裁剪")
                return face_crops

            img = Image.open(image_path)
            for i, face in enumerate(faces):
                box = face.get("box", {})
                if not box:
                    continue
                # CompreFace box 格式: {top, left, width, height}
                left = max(0, int(box.get("left", 0)))
                top = max(0, int(box.get("top", 0)))
                width = int(box.get("width", 0))
                height = int(box.get("height", 0))
                if width < 10 or height < 10:
                    continue
                right = min(img.width, left + width)
                bottom = min(img.height, top + height)
                crop = img.crop((left, top, right, bottom))

                tmp = tempfile.NamedTemporaryFile(
                    delete=False, suffix=f"_face_{i}.png"
                )
                tmp.close()
                crop.save(tmp.name)
                face_crops.append(tmp.name)
        except Exception as e:
            logger.warning(f"人脸检测/裁剪失败: {e}")
        return face_crops

    def _crop_text_regions(
        self, image_path: str, num_regions: int = 3
    ) -> List[str]:
        """简单的文字区域裁剪（上中下三等分）"""
        crops: List[str] = []
        try:
            from PIL import Image
        except ImportError:
            logger.warning("Pillow 未安装，跳过文字区域裁剪")
            return crops

        try:
            img = Image.open(image_path)
            w, h = img.size
            region_h = h // num_regions
            for i in range(num_regions):
                top = i * region_h
                bottom = (i + 1) * region_h if i < num_regions - 1 else h
                crop = img.crop((0, top, w, bottom))

                tmp = tempfile.NamedTemporaryFile(
                    delete=False, suffix=f"_text_{i}.png"
                )
                tmp.close()
                crop.save(tmp.name)
                crops.append(tmp.name)
        except Exception as e:
            logger.warning(f"文字区域裁剪失败: {e}")
        return crops

    def _crop_top_region(
        self, image_path: str, height_ratio: float = 0.25
    ) -> Optional[str]:
        """裁剪图像顶部区域（用于 Logo 检测）"""
        try:
            from PIL import Image
        except ImportError:
            return None

        try:
            img = Image.open(image_path)
            w, h = img.size
            crop_h = int(h * height_ratio)
            crop = img.crop((0, 0, w, crop_h))

            tmp = tempfile.NamedTemporaryFile(
                delete=False, suffix="_logo.png"
            )
            tmp.close()
            crop.save(tmp.name)
            return tmp.name
        except Exception as e:
            logger.warning(f"顶部区域裁剪失败: {e}")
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
