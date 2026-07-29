"""ChatTTS 语音合成引擎（服务器端）

模型路径从 config.CHATTTS_MODEL_DIR 获取。
默认使用 CPU 推理（服务器端不需要 GPU 加速，避免与 LM Studio 争用显存）。
"""
import base64
import os
from pathlib import Path
from typing import Optional

import config as cfg
from safety import get_logger

logger = get_logger("tts")


class ChatTTSEngine:
    """ChatTTS 语音合成引擎

    特性：
      - 中文语音合成
      - 音色随机（可指定 seed 复现）
      - 速度控制
      - 归一化输出
    """

    def __init__(
        self,
        device: str = "cpu",
        speaker_seed: int = 42,
        speed: float = 1.0,
        temperature: float = 0.3,
    ):
        """
        Args:
            device: 推理设备（cpu / cuda）
            speaker_seed: 音色种子（同一种子每次生成相同音色）
            speed: 语速倍率（1.0 = 正常）
            temperature: 采样温度
        """
        # 延迟导入，避免缺失依赖时整个模块无法导入
        import ChatTTS
        import torch
        import torchaudio
        import numpy as np

        self._torch = torch
        self._torchaudio = torchaudio
        self._np = np

        self.device = device
        self.speaker_seed = speaker_seed
        self.speed = speed
        self.temperature = temperature

        logger.info(
            f"[TTS] 初始化: device={device}, speaker_seed={speaker_seed}, "
            f"speed={speed}, temperature={temperature}"
        )

        # 加载 ChatTTS 模型
        logger.info(f"[TTS] 正在加载 ChatTTS 模型...")
        self.chat = ChatTTS.Chat()
        # 从本地路径加载（如果存在）
        model_dir = Path(cfg.CHATTTS_MODEL_DIR)
        if model_dir.exists():
            logger.info(f"[TTS] 从本地加载: {model_dir}")
            # ChatTTS 会自动从 local_path 加载
            os.environ["CHATTTS_HOME"] = str(model_dir.parent)
        self.chat.load(compile=False)

        # 生成音色
        torch.manual_seed(self.speaker_seed)
        self.speaker_embedding = self.chat.sample_random_speaker()

        logger.info("[TTS] ChatTTS 模型加载完成")

    def synthesize(self, text: str) -> tuple:
        """合成语音。

        Args:
            text: 待合成的文本

        Returns:
            (audio, sample_rate): 音频数据（numpy float32 数组）和采样率
        """
        np = self._np
        torch = self._torch

        if not text.strip():
            raise ValueError("Text is empty")

        try:
            params_infer = self.chat.InferCodeParams(
                spk_emb=self.speaker_embedding,
                temperature=self.temperature,
                top_p=0.7,
                top_k=20,
            )

            params_refine = self.chat.InferRefineParams(
                oral=2,
                laugh=1,
                breath=1,
            )

            wavs = self.chat.infer(
                [text],
                params_infer_code=params_infer,
                params_refine_speech=params_refine,
                stream=False,
            )

            audio = wavs[0]

            if isinstance(audio, torch.Tensor):
                audio = audio.cpu().numpy()

            audio = audio.astype(np.float32)

            # 归一化
            max_val = np.max(np.abs(audio))
            if max_val > 0:
                audio = audio / max_val

            sample_rate = 24000

            logger.info(
                f"[TTS] 合成完成: text_length={len(text)}, "
                f"audio_length={len(audio)} samples ({len(audio) / sample_rate:.2f}s)"
            )
            return audio, sample_rate

        except Exception as e:
            logger.error(f"[TTS] 合成失败: {type(e).__name__}: {e}")
            raise RuntimeError(f"ChatTTS synthesis error: {str(e)}")

    def save(self, text: str, output_path: str) -> str:
        """合成语音并保存到文件。

        Args:
            text: 待合成的文本
            output_path: 输出文件路径（wav 格式）

        Returns:
            输出文件路径
        """
        audio, sample_rate = self.synthesize(text)

        audio_tensor = self._torch.from_numpy(audio).unsqueeze(0)

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        self._torchaudio.save(
            str(output_path),
            audio_tensor,
            sample_rate,
        )

        logger.info(f"[TTS] 已保存到: {output_path}")
        return str(output_path)

    def synthesize_to_base64(self, text: str) -> dict:
        """合成语音并返回 base64 编码。

        Args:
            text: 待合成的文本

        Returns:
            {"audio_base64": "...", "sample_rate": 24000, "format": "wav"}
        """
        import io
        audio, sample_rate = self.synthesize(text)

        # 转为 wav 字节流
        buffer = io.BytesIO()
        audio_tensor = self._torch.from_numpy(audio).unsqueeze(0)
        self._torchaudio.save(
            buffer,
            audio_tensor,
            sample_rate,
            format="wav",
        )
        audio_bytes = buffer.getvalue()
        audio_base64 = base64.b64encode(audio_bytes).decode("utf-8")

        logger.info(
            f"[TTS] 合成并编码为 base64: text_length={len(text)}, "
            f"bytes={len(audio_bytes)}"
        )
        return {
            "audio_base64": audio_base64,
            "sample_rate": sample_rate,
            "format": "wav",
        }


# 全局单例
_tts_instance: Optional[ChatTTSEngine] = None


def get_tts() -> ChatTTSEngine:
    """获取 TTS 实例（首次调用时初始化）"""
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = ChatTTSEngine()
    return _tts_instance
