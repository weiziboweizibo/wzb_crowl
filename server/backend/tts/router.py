"""TTS 语音合成路由（FastAPI APIRouter）

端点：
  POST /tts/synthesize — 文本转语音（返回 base64 音频）
  POST /voice/chat     — 语音对话（接收音频 → STT → 对话 → TTS → 返回音频）
"""
import asyncio
import base64
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from pydantic import BaseModel

from safety import get_logger

logger = get_logger("tts.router")

router = APIRouter()


class SynthesizeRequest(BaseModel):
    """语音合成请求。"""
    text: str


class SynthesizeResponse(BaseModel):
    """语音合成响应。"""
    audio_base64: str
    sample_rate: int = 24000
    format: str = "wav"


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize(req: SynthesizeRequest):
    """文本转语音。

    接收文本，使用 ChatTTS 合成语音，返回 base64 编码的 wav 音频。
    """
    from .chattts_engine import get_tts

    if not req.text.strip():
        raise HTTPException(status_code=400, detail="text 不能为空")

    try:
        tts = get_tts()
        result = await asyncio.to_thread(tts.synthesize_to_base64, req.text)
        logger.info(
            f"[tts/synthesize] 合成完成: text_length={len(req.text)}, "
            f"bytes={len(result['audio_base64'])}"
        )
        return SynthesizeResponse(
            audio_base64=result["audio_base64"],
            sample_rate=result["sample_rate"],
            format=result["format"],
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[tts/synthesize] 失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"语音合成失败: {type(e).__name__}: {str(e)[:200]}",
        )


@router.post("/voice/chat")
async def voice_chat(file: UploadFile = File(...), request: Request = None):
    """语音对话（完整流程）。

    流程：
      1. 接收音频文件
      2. STT 识别为文本
      3. 调用 LLM 生成回复
      4. TTS 合成回复语音
      5. 返回识别文本、回复文本和回复音频

    返回：
      {
          "user_text": "...",         # 用户语音识别结果
          "reply_text": "...",        # LLM 回复文本
          "thinking": "...",          # LLM 思考过程
          "audio_base64": "...",      # 回复音频（base64 wav）
          "sample_rate": 24000,
      }
    """
    from stt.whisper_engine import get_stt
    from tts.chattts_engine import get_tts
    from llm.client import get_llm_client
    from prompts.system_prompt import get_system_prompt
    from chat.history import build_messages_for_llm, save_message
    from chat.router import _get_device_id

    device_id = _get_device_id(request) if request else "default"

    tmp_path = None
    try:
        # 1. 保存音频文件
        suffix = Path(file.filename or "").suffix or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        logger.info(f"[voice/chat] 收到音频: {file.filename}, {len(content)} bytes")

        # 2. STT 识别
        stt = get_stt()
        user_text = await asyncio.to_thread(stt.transcribe_file, tmp_path)
        # 清理临时文件
        Path(tmp_path).unlink()
        tmp_path = None

        if not user_text.strip():
            raise HTTPException(status_code=400, detail="未识别到语音内容")

        logger.info(f"[voice/chat] STT 识别: '{user_text[:50]}'")

        # 3. 调用 LLM 生成回复
        system_prompt = get_system_prompt()
        messages = build_messages_for_llm(
            device_id=device_id,
            user_message=user_text,
            system_prompt=system_prompt,
        )

        client = get_llm_client()
        result = await asyncio.to_thread(client.chat, messages)
        reply_text = result["reply"]

        # 保存对话历史
        save_message(device_id=device_id, role="user", content=user_text)
        save_message(
            device_id=device_id,
            role="assistant",
            content=result["full_response"],
            thinking=result.get("thinking"),
            tokens_used=result.get("usage", {}).get("total_tokens"),
        )

        # 4. TTS 合成回复
        tts = get_tts()
        audio_result = await asyncio.to_thread(tts.synthesize_to_base64, reply_text)

        logger.info(
            f"[voice/chat] 完成: user='{user_text[:30]}', "
            f"reply='{reply_text[:30]}', audio_bytes={len(audio_result['audio_base64'])}"
        )

        return {
            "user_text": user_text,
            "reply_text": reply_text,
            "thinking": result.get("thinking", ""),
            "audio_base64": audio_result["audio_base64"],
            "sample_rate": audio_result["sample_rate"],
            "format": "wav",
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[voice/chat] 失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"语音对话失败: {type(e).__name__}: {str(e)[:200]}",
        )
    finally:
        if tmp_path:
            try:
                Path(tmp_path).unlink()
            except Exception:
                pass
