"""STT 语音识别模块

基于 faster-whisper：
- 优先从本地路径加载模型
- 失败时从 HuggingFace 镜像下载
- 支持 VAD 过滤、语言检测

模型路径：server/backend/data/whisper_model/
"""
from .whisper_engine import WhisperEngine, get_stt
from .router import router

__all__ = ["WhisperEngine", "get_stt", "router"]
