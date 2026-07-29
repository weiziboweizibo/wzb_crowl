"""STT 语音识别路由（FastAPI APIRouter）

端点：
  POST /stt/transcribe — 音频转录

支持两种输入：
  1. multipart 文件上传（file 字段）
  2. JSON body base64 音频（audio_base64 字段，需指定格式）
"""
import asyncio
import base64
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Body
from pydantic import BaseModel
from typing import Optional

from safety import get_logger

logger = get_logger("stt.router")

router = APIRouter()


class TranscribeRequest(BaseModel):
    """base64 音频转录请求。"""
    audio_base64: str
    format: str = "wav"  # wav / mp3 / m4a / flac 等


@router.post("/transcribe")
async def transcribe(
    file: Optional[UploadFile] = File(None),
    request_body: Optional[TranscribeRequest] = Body(None),
):
    """音频转录端点。

    支持两种调用方式：
      1. multipart/form-data：上传文件（file 字段）
      2. application/json：发送 base64 音频（audio_base64 字段）

    返回：
      {"text": "识别出的文本"}
    """
    from .whisper_engine import get_stt

    tmp_path = None
    try:
        if file is not None:
            # 方式 1：上传文件
            suffix = Path(file.filename or "").suffix or ".wav"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                content = await file.read()
                tmp.write(content)
                tmp_path = tmp.name
            logger.info(
                f"[stt/transcribe] 收到文件: filename={file.filename}, "
                f"size={len(content)} bytes"
            )
        elif request_body is not None:
            # 方式 2：base64 音频
            try:
                audio_bytes = base64.b64decode(request_body.audio_base64)
            except Exception as e:
                raise HTTPException(
                    status_code=400,
                    detail=f"base64 解码失败: {type(e).__name__}: {e}",
                )
            suffix = f".{request_body.format}"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name
            logger.info(
                f"[stt/transcribe] 收到 base64 音频: format={request_body.format}, "
                f"size={len(audio_bytes)} bytes"
            )
        else:
            raise HTTPException(
                status_code=400,
                detail="需要提供 file 字段（multipart）或 audio_base64 字段（JSON）",
            )

        # 识别
        stt = get_stt()
        text = await asyncio.to_thread(stt.transcribe_file, tmp_path)

        logger.info(f"[stt/transcribe] 转录完成: text='{text[:50]}...'")
        return {"text": text}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[stt/transcribe] 失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"语音识别失败: {type(e).__name__}: {str(e)[:200]}",
        )
    finally:
        # 清理临时文件
        if tmp_path:
            try:
                Path(tmp_path).unlink()
            except Exception:
                pass
