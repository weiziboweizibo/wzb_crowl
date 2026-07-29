"""TTS 语音合成模块

基于 ChatTTS：
- 中文语音合成
- 音色随机（可指定 seed）
- 速度控制

模型路径：server/backend/data/chattts_model/
"""
from .chattts_engine import ChatTTSEngine, get_tts
from .router import router

__all__ = ["ChatTTSEngine", "get_tts", "router"]
