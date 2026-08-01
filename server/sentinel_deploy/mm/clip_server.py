"""SENTINEL-OSINT CLIP 图像/文本嵌入服务.

基于 transformers 加载 openai/clip-vit-large-patch14，提供嵌入与相似度端点。
端点：
    POST /embed_image  接收图片路径或 URL，返回嵌入向量。
    POST /embed_text   接收文本，返回嵌入向量。
    POST /similarity   接收图片+文本，返回相似度 0-1。
"""
import os
import io
import logging
import urllib.request

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clip")

app = FastAPI(title="SENTINEL CLIP Service", version="1.0.0")

MODEL_PATH = os.getenv("CLIP_MODEL_PATH", "openai/clip-vit-large-patch14")

logger.info("Loading CLIP model from %s", MODEL_PATH)

model = CLIPModel.from_pretrained(MODEL_PATH)
processor = CLIPProcessor.from_pretrained(MODEL_PATH)
model.eval()


class ImageRequest(BaseModel):
    path: str | None = None
    url: str | None = None


class TextRequest(BaseModel):
    text: str


class SimilarityRequest(BaseModel):
    path: str | None = None
    url: str | None = None
    text: str


def _load_image(req) -> Image.Image:
    if req.url:
        with urllib.request.urlopen(req.url) as resp:
            return Image.open(io.BytesIO(resp.read())).convert("RGB")
    if req.path:
        return Image.open(req.path).convert("RGB")
    raise HTTPException(status_code=400, detail="path or url required")


@app.post("/embed_image")
def embed_image(req: ImageRequest):
    image = _load_image(req)
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():
        features = model.get_image_features(**inputs)
    vec = features[0].cpu().tolist()
    return {"vector": vec, "dim": len(vec)}


@app.post("/embed_text")
def embed_text(req: TextRequest):
    inputs = processor(text=[req.text], return_tensors="pt", padding=True)
    with torch.no_grad():
        features = model.get_text_features(**inputs)
    vec = features[0].cpu().tolist()
    return {"vector": vec, "dim": len(vec)}


@app.post("/similarity")
def similarity(req: SimilarityRequest):
    image = _load_image(req)
    inputs = processor(images=image, text=[req.text], return_tensors="pt", padding=True)
    with torch.no_grad():
        outputs = model(**inputs)
    # logits_per_image 为余弦相似度 * 100，归一化到 [0, 1]
    raw = outputs.logits_per_image[0, 0].item()
    score = (raw + 1.0) / 2.0
    score = max(0.0, min(1.0, score))
    return {"similarity": score}


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_PATH}
