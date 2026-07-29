"""CLIP 图像/文本嵌入服务（原生 Python 替代 Docker 容器）

替代 sentinel_deploy/mm/Dockerfile.clip 构建的 CLIP 容器，
使用 transformers 加载 openai/clip-vit-large-patch14 模型（CPU 模式）。
端口：8101

端点：
    POST /embed_image   图像嵌入（接收图片路径或 URL）
    POST /embed_text    文本嵌入
    POST /similarity    图文相似度（0-1）
    GET  /health        健康检查

模型加载失败时优雅降级，返回 768 维零向量。
可独立运行：python3 clip_service.py
"""
import os
import io
import asyncio
import logging
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# ============================================
# 日志配置
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("clip")

# ============================================
# 配置（环境变量可覆盖）
# ============================================
MODEL_PATH = os.getenv("CLIP_MODEL_PATH", "openai/clip-vit-large-patch14")
SERVICE_HOST = os.getenv("CLIP_HOST", "XXX.XX.XX.XX")
SERVICE_PORT = int(os.getenv("CLIP_PORT", "8101"))
DEVICE = "cpu"  # 强制 CPU 模式
EMBED_DIM = 768  # clip-vit-large-patch14 嵌入维度

app = FastAPI(title="SENTINEL CLIP Service", version="1.0.0")

# ============================================
# 模型加载（优雅降级：失败时使用零向量）
# ============================================
_model = None
_processor = None
_torch = None
_model_loaded = False


def _load_model():
    """尝试加载 CLIP 模型，失败则保持降级模式"""
    global _model, _processor, _torch, _model_loaded
    if _model_loaded:
        return
    _model_loaded = True  # 标记已尝试加载，避免重复尝试
    try:
        import torch
        from transformers import CLIPModel, CLIPProcessor

        _torch = torch
        logger.info("正在加载 CLIP 模型: %s（设备: %s）", MODEL_PATH, DEVICE)
        _model = CLIPModel.from_pretrained(
            MODEL_PATH, trust_remote_code=True
        )
        _processor = CLIPProcessor.from_pretrained(
            MODEL_PATH, trust_remote_code=True
        )
        _model.to(DEVICE)
        _model.eval()
        logger.info("CLIP 模型加载成功")
    except Exception as e:
        logger.warning("CLIP 模型加载失败（降级为零向量模式）: %s", e)
        _model = None
        _processor = None
        _torch = None


@app.on_event("startup")
async def _startup_load_model():
    """启动时在后台线程加载模型，不阻塞端口监听"""
    await asyncio.to_thread(_load_model)


# ============================================
# 请求模型
# ============================================
class ImageRequest(BaseModel):
    path: Optional[str] = None
    url: Optional[str] = None


class TextRequest(BaseModel):
    text: str


class SimilarityRequest(BaseModel):
    path: Optional[str] = None
    url: Optional[str] = None
    text: str


# ============================================
# 辅助方法
# ============================================
def _zero_vector() -> List[float]:
    """生成 768 维零向量"""
    return [0.0] * EMBED_DIM


async def _load_image(req) -> Any:
    """加载图片为 PIL.Image

    URL 通过 httpx 异步下载，本地路径用 PIL 读取。
    """
    from PIL import Image

    if req.url:
        # 异步下载图片
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            resp = await client.get(req.url)
            if resp.status_code != 200:
                raise HTTPException(status_code=400, detail=f"图片下载失败: HTTP {resp.status_code}")
            return Image.open(io.BytesIO(resp.content)).convert("RGB")
    if req.path:
        return Image.open(req.path).convert("RGB")
    raise HTTPException(status_code=400, detail="path 或 url 必填")


def _embed_image_sync(image: Any) -> List[float]:
    """同步计算图像嵌入向量"""
    if _model is None or _processor is None:
        return _zero_vector()
    inputs = _processor(images=image, return_tensors="pt")
    inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
    with _torch.no_grad():
        features = _model.get_image_features(**inputs)
    return features[0].cpu().tolist()


def _embed_text_sync(text: str) -> List[float]:
    """同步计算文本嵌入向量"""
    if _model is None or _processor is None:
        return _zero_vector()
    inputs = _processor(text=[text], return_tensors="pt", padding=True)
    inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
    with _torch.no_grad():
        features = _model.get_text_features(**inputs)
    return features[0].cpu().tolist()


def _similarity_sync(image: Any, text: str) -> float:
    """同步计算图文相似度（0-1）"""
    if _model is None or _processor is None:
        return 0.0
    inputs = _processor(images=image, text=[text], return_tensors="pt", padding=True)
    inputs = {k: v.to(DEVICE) for k, v in inputs.items()}
    with _torch.no_grad():
        outputs = _model(**inputs)
    # logits_per_image 为余弦相似度 * 100，归一化到 [0, 1]
    raw = outputs.logits_per_image[0, 0].item()
    score = (raw + 1.0) / 2.0
    return max(0.0, min(1.0, score))


# ============================================
# API 端点
# ============================================
@app.post("/embed_image")
async def embed_image(req: ImageRequest):
    """图像嵌入

    返回 {"vector": [...], "embedding": [...], "dim": 768}
    模型不可用时返回零向量。
    """
    try:
        image = await _load_image(req)
        vec = await asyncio.to_thread(_embed_image_sync, image)
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("图像嵌入失败（降级为零向量）: %s", e)
        vec = _zero_vector()
    return {"vector": vec, "embedding": vec, "dim": len(vec)}


@app.post("/embed_text")
async def embed_text(req: TextRequest):
    """文本嵌入

    返回 {"vector": [...], "embedding": [...], "dim": 768}
    模型不可用时返回零向量。
    """
    try:
        vec = await asyncio.to_thread(_embed_text_sync, req.text)
    except Exception as e:
        logger.warning("文本嵌入失败（降级为零向量）: %s", e)
        vec = _zero_vector()
    return {"vector": vec, "embedding": vec, "dim": len(vec)}


@app.post("/similarity")
async def similarity(req: SimilarityRequest):
    """图文相似度

    返回 {"similarity": 0.0-1.0}
    模型不可用时返回 0.0。
    """
    try:
        image = await _load_image(req)
        score = await asyncio.to_thread(_similarity_sync, image, req.text)
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("相似度计算失败（降级为 0.0）: %s", e)
        score = 0.0
    return {"similarity": score}


@app.get("/health")
async def health():
    """健康检查"""
    return {
        "status": "ok",
        "service": "clip",
        "model": MODEL_PATH,
        "model_loaded": _model is not None,
        "device": DEVICE,
        "dim": EMBED_DIM,
    }


@app.get("/")
async def root():
    """根路径信息"""
    return {
        "service": "CLIP Service",
        "model": MODEL_PATH,
        "endpoints": ["/embed_image", "/embed_text", "/similarity", "/health"],
    }


# ============================================
# 独立运行入口
# ============================================
if __name__ == "__main__":
    import uvicorn

    logger.info("启动 CLIP 服务: %s:%d (模型=%s, 设备=%s)", SERVICE_HOST, SERVICE_PORT, MODEL_PATH, DEVICE)
    uvicorn.run(app, host=SERVICE_HOST, port=SERVICE_PORT, log_level="info")
