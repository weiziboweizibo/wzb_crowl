"""SENTINEL-OSINT Whisper 转录服务.

基于 faster-whisper 加载 large-v3-turbo 模型，提供音频转录 HTTP 端点。
端点：
    POST /transcribe  接收音频文件路径或 URL，返回转录文本、语言、时长。
"""
import os
import tempfile
import logging
import urllib.request

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from faster_whisper import WhisperModel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("whisper")

app = FastAPI(title="SENTINEL Whisper Service", version="1.0.0")

MODEL_PATH = os.getenv("WHISPER_MODEL_PATH", "/models/whisper-large-v3-turbo")
DEVICE = os.getenv("WHISPER_DEVICE", "cuda")
COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "float16")

logger.info("Loading Whisper model from %s (device=%s, compute_type=%s)",
            MODEL_PATH, DEVICE, COMPUTE_TYPE)

model = WhisperModel(MODEL_PATH, device=DEVICE, compute_type=COMPUTE_TYPE)


class TranscribeRequest(BaseModel):
    path: str | None = None
    url: str | None = None


def _resolve_audio(req: TranscribeRequest) -> tuple[str, bool]:
    """返回 (音频路径, 是否为临时文件需要清理)。"""
    if req.url:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".audio")
        tmp.close()
        logger.info("Downloading audio from %s", req.url)
        urllib.request.urlretrieve(req.url, tmp.name)
        return tmp.name, True
    if req.path:
        return req.path, False
    raise HTTPException(status_code=400, detail="path or url required")


@app.post("/transcribe")
def transcribe(req: TranscribeRequest):
    audio_path, is_tmp = _resolve_audio(req)
    try:
        segments, info = model.transcribe(audio_path, beam_size=5)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return {
            "text": text,
            "language": info.language,
            "duration": float(info.duration),
        }
    finally:
        if is_tmp:
            try:
                os.unlink(audio_path)
            except OSError:
                pass


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_PATH}
