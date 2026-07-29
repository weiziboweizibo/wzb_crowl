"""faster-whisper 语音识别引擎（服务器端）

优先从本地路径加载模型，规避 HuggingFace SSL/网络问题。
设置 HF 镜像站作为在线下载回退。

模型路径：server/backend/data/whisper_model/
模型大小从 config.WHISPER_MODEL 获取。
"""
import os
from pathlib import Path
from typing import Optional

import numpy as np

# 在 import faster_whisper 之前设置镜像和 SSL（国内用户友好）
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import config as cfg
from safety import get_logger

logger = get_logger("stt")

# 模型本地路径：server/backend/data/whisper_model/
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_LOCAL_MODEL_DIR = _BACKEND_DIR / "data" / "whisper_model"


class WhisperEngine:
    """faster-whisper 语音识别引擎

    特性：
      - 优先从本地路径加载模型
      - 失败时从 HuggingFace 镜像（hf-mirror.com）下载
      - 支持 VAD 过滤（自动跳过静音段）
      - 支持语言检测和指定语言
    """

    def __init__(
        self,
        model_size: Optional[str] = None,
        device: str = "cpu",
        compute_type: str = "int8",
        language: Optional[str] = "zh",
    ):
        """
        Args:
            model_size: 模型大小（tiny/base/small/medium/large-v3 等），
                       默认从 config.WHISPER_MODEL 获取
            device: 推理设备（cpu / cuda）
            compute_type: 计算精度（int8 / int8_float16 / float16 / float32）
            language: 强制语言代码（None 表示自动检测）
        """
        self.model_size = model_size or cfg.WHISPER_MODEL
        self.device = device
        self.compute_type = compute_type
        self.language = language
        self._local_path: Optional[Path] = _LOCAL_MODEL_DIR

        logger.info(
            f"[STT] 初始化: model_size={self.model_size}, device={self.device}, "
            f"compute_type={self.compute_type}, language={self.language}, "
            f"local_path={self._local_path}"
        )
        self.model = self._load_model()
        logger.info("[STT] Whisper 模型加载完成")

    def _load_model(self):
        """加载 Whisper 模型：优先本地，回退在线下载（镜像）"""
        # 延迟导入，避免缺失依赖时整个模块无法导入
        from faster_whisper import WhisperModel

        # 第 1 优先级：本地路径
        if self._local_path and self._local_path.exists():
            has_weights = (
                (self._local_path / "model.bin").exists()
                or (self._local_path / "model.safetensors").exists()
            )
            if has_weights:
                logger.info(f"[STT] 正在从本地加载 Whisper 模型: {self._local_path}")
                try:
                    return WhisperModel(
                        str(self._local_path),
                        device=self.device,
                        compute_type=self.compute_type,
                    )
                except Exception as e:
                    logger.warning(
                        f"[STT] 本地模型加载失败: {type(e).__name__}: {e}，将尝试在线下载"
                    )

        # 第 2 优先级：在线下载（使用 hf-mirror.com 镜像）
        logger.info(
            f"[STT] 正在从镜像下载 Whisper 模型: Systran/faster-whisper-{self.model_size}"
        )
        try:
            return WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
        except Exception as e:
            logger.error(f"[STT] 在线下载失败: {type(e).__name__}: {e}")
            raise RuntimeError(
                f"Whisper 模型加载失败。请执行下载脚本，或检查网络。错误: {e}"
            )

    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """识别音频中的语音。

        Args:
            audio_data: 音频数据（numpy 数组，float32 单声道）
            sample_rate: 采样率（默认 16000）

        Returns:
            识别出的文本
        """
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)

        if np.max(np.abs(audio_data)) > 1.0:
            audio_data = audio_data / np.max(np.abs(audio_data))

        if len(audio_data.shape) > 1 and audio_data.shape[1] > 1:
            audio_data = np.mean(audio_data, axis=1)

        try:
            segments, info = self.model.transcribe(
                audio_data,
                language=self.language,
                beam_size=5,
                vad_filter=True,
            )
            text = "".join([segment.text for segment in segments])
            logger.info(
                f"[STT] 转录完成: language={info.language}, "
                f"duration={info.duration:.2f}s, text_length={len(text)}"
            )
            return text.strip()
        except Exception as e:
            logger.error(f"[STT] 转录失败: {type(e).__name__}: {e}")
            raise RuntimeError(f"Whisper transcription error: {str(e)}")

    def transcribe_file(self, audio_path: str) -> str:
        """识别音频文件。

        Args:
            audio_path: 音频文件路径

        Returns:
            识别出的文本
        """
        try:
            segments, info = self.model.transcribe(
                audio_path,
                language=self.language,
                beam_size=5,
                vad_filter=True,
            )
            text = "".join([segment.text for segment in segments])
            logger.info(
                f"[STT] 文件转录完成: file={audio_path}, "
                f"language={info.language}, duration={info.duration:.2f}s, "
                f"text_length={len(text)}"
            )
            return text.strip()
        except Exception as e:
            logger.error(f"[STT] 文件转录失败: {type(e).__name__}: {e}")
            raise RuntimeError(f"Whisper file transcription error: {str(e)}")


# 全局单例
_stt_instance: Optional[WhisperEngine] = None


def get_stt() -> WhisperEngine:
    """获取 STT 实例（首次调用时初始化）"""
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = WhisperEngine()
    return _stt_instance
