# 桌面宠物陪伴模式 AI 系统后端实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现桌面宠物的陪伴模式 AI 后端系统，支持语音输入输出，使用本地 Ollama + faster-whisper + ChatTTS

**Architecture:** Python FastAPI 提供 HTTP API，集成 Ollama LLM、faster-whisper STT、ChatTTS TTS，所有模型本地部署

**Tech Stack:** 
- Python 3.10+
- FastAPI (HTTP API)
- Ollama (LLM: qwen3.5:4b)
- faster-whisper (STT: 语音识别)
- ChatTTS (TTS: 语音合成)
- sounddevice + soundfile (音频录制/播放)

---

## 文件结构

```
pet_ai/
├── backend/
│   ├── main.py                    # FastAPI 入口，API 路由
│   ├── config.py                  # 配置管理（模型路径、参数等）
│   ├── llm/
│   │   ├── __init__.py
│   │   └── ollama_client.py       # Ollama 客户端封装
│   ├── stt/
│   │   ├── __init__.py
│   │   └── whisper_engine.py      # faster-whisper 语音识别
│   ├── tts/
│   │   ├── __init__.py
│   │   └── chattts_engine.py      # ChatTTS 语音合成
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── recorder.py            # 麦克风录音
│   │   └── player.py              # 音频播放
│   ├── prompts/
│   │   └── system_prompt.py       # 系统提示词加载
│   └── requirements.txt           # Python 依赖
└── IDENTITY.md                    # 系统提示词文件（已存在）
```

---

## Task 1: 项目初始化与配置管理

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/config.py`
- Create: `backend/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
# Web Framework
fastapi==0.109.0
uvicorn[standard]==0.27.0

# LLM
ollama==0.1.7

# Speech-to-Text
faster-whisper==1.0.1

# Text-to-Speech
ChatTTS==0.1.0
torch==2.2.0
torchaudio==2.2.0

# Audio Processing
sounddevice==0.4.6
soundfile==0.12.1
numpy==1.26.4

# Utilities
python-dotenv==1.0.1
pydantic==2.6.1
```

- [ ] **Step 2: 创建配置管理模块**

```python
# backend/config.py
"""配置管理模块"""
from pathlib import Path
from pydantic import BaseModel
from typing import Optional

class OllamaConfig(BaseModel):
    """Ollama LLM 配置"""
    base_url: str = "http://localhost:11434"
    model: str = "qwen3.5:4b"
    temperature: float = 0.7
    max_tokens: int = 2048

class WhisperConfig(BaseModel):
    """faster-whisper STT 配置"""
    model_size: str = "base"  # tiny, base, small, medium, large-v3
    device: str = "cpu"  # cpu 或 cuda
    compute_type: str = "int8"  # int8, float16, float32
    language: str = "zh"

class ChatTTSConfig(BaseModel):
    """ChatTTS TTS 配置"""
    device: str = "cpu"  # cpu 或 cuda
    speaker_seed: int = 42  # 固定音色
    speed: float = 1.0
    temperature: float = 0.3

class AppConfig(BaseModel):
    """应用总配置"""
    # 路径
    project_root: Path = Path(__file__).parent.parent
    identity_file: Path = Path(__file__).parent.parent / "IDENTITY.md"
    
    # 服务
    host: str = "XXX.XX.XX.XX"
    port: int = 8000
    
    # 子配置
    ollama: OllamaConfig = OllamaConfig()
    whisper: WhisperConfig = WhisperConfig()
    chattts: ChatTTSConfig = ChatTTSConfig()
    
    # 音频
    sample_rate: int = 16000
    channels: int = 1

# 全局配置实例
config = AppConfig()
```

- [ ] **Step 3: 创建包初始化文件**

```python
# backend/__init__.py
"""桌面宠物 AI 后端"""
__version__ = "0.1.0"
```

- [ ] **Step 4: 验证配置加载**

```bash
cd backend
python -c "from config import config; print(f'Config loaded: {config.host}:{config.port}')"
```

Expected: `Config loaded: XXX.XX.XX.XX:8000`

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt backend/config.py backend/__init__.py
git commit -m "feat: add project initialization and config management"
```

---

## Task 2: 系统提示词加载

**Files:**
- Create: `backend/prompts/__init__.py`
- Create: `backend/prompts/system_prompt.py`

- [ ] **Step 1: 创建 prompts 包初始化**

```python
# backend/prompts/__init__.py
"""系统提示词模块"""
```

- [ ] **Step 2: 实现系统提示词加载**

```python
# backend/prompts/system_prompt.py
"""系统提示词加载模块"""
from pathlib import Path
from config import config

def load_system_prompt() -> str:
    """
    从 IDENTITY.md 加载系统提示词
    
    Returns:
        str: 系统提示词内容
    """
    identity_path = config.identity_file
    
    if not identity_path.exists():
        raise FileNotFoundError(f"Identity file not found: {identity_path}")
    
    content = identity_path.read_text(encoding="utf-8")
    
    # 添加对话指令前缀
    prompt_prefix = """你是Crowl，一个可爱粘人的狐娘女仆。你现在正在和主人对话。
请用简短、可爱、粘人的语气回答主人的话。回答要口语化，像真的在聊天一样。
可以适当加入一些语气词（呢、呀、啦、嘛）和表情描述（*摇尾巴*、*歪头*）。
每次回答控制在 1-3 句话，不要太长。

"""
    
    return prompt_prefix + content

# 缓存提示词
_system_prompt_cache: str | None = None

def get_system_prompt() -> str:
    """获取系统提示词（带缓存）"""
    global _system_prompt_cache
    if _system_prompt_cache is None:
        _system_prompt_cache = load_system_prompt()
    return _system_prompt_cache

def reload_system_prompt() -> str:
    """重新加载系统提示词"""
    global _system_prompt_cache
    _system_prompt_cache = None
    return get_system_prompt()
```

- [ ] **Step 3: 验证提示词加载**

```bash
cd backend
python -c "from prompts.system_prompt import get_system_prompt; prompt = get_system_prompt(); print(f'Prompt loaded: {len(prompt)} chars'); print(prompt[:200])"
```

Expected: 显示提示词前 200 字符

- [ ] **Step 4: Commit**

```bash
git add backend/prompts/
git commit -m "feat: add system prompt loader"
```

---

## Task 3: Ollama LLM 客户端

**Files:**
- Create: `backend/llm/__init__.py`
- Create: `backend/llm/ollama_client.py`

- [ ] **Step 1: 创建 llm 包初始化**

```python
# backend/llm/__init__.py
"""LLM 模块"""
```

- [ ] **Step 2: 实现 Ollama 客户端**

```python
# backend/llm/ollama_client.py
"""Ollama LLM 客户端"""
import ollama
from typing import List, Dict, Optional
from config import config
from prompts.system_prompt import get_system_prompt

class OllamaClient:
    """Ollama LLM 客户端封装"""
    
    def __init__(self):
        self.client = ollama.Client(host=config.ollama.base_url)
        self.model = config.ollama.model
        self.temperature = config.ollama.temperature
        self.max_tokens = config.ollama.max_tokens
        
        # 对话历史
        self.conversation_history: List[Dict[str, str]] = []
        
    def chat(self, user_message: str, stream: bool = False) -> str:
        """
        发送消息并获取回复
        
        Args:
            user_message: 用户消息
            stream: 是否流式输出（暂不支持）
            
        Returns:
            str: AI 回复
        """
        # 添加用户消息到历史
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        # 构建消息列表
        messages = [
            {"role": "system", "content": get_system_prompt()}
        ] + self.conversation_history
        
        try:
            # 调用 Ollama
            response = self.client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens
                }
            )
            
            assistant_message = response["message"]["content"]
            
            # 添加助手回复到历史
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message
            })
            
            # 限制历史长度（保留最近 10 轮对话）
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            return assistant_message
            
        except Exception as e:
            # 发生错误时移除刚添加的用户消息
            self.conversation_history.pop()
            raise RuntimeError(f"Ollama error: {str(e)}")
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history.clear()
    
    def get_history(self) -> List[Dict[str, str]]:
        """获取对话历史"""
        return self.conversation_history.copy()

# 全局客户端实例
llm_client = OllamaClient()
```

- [ ] **Step 3: 验证 Ollama 连接**

```bash
# 确保 Ollama 正在运行
ollama list
# 应该看到 qwen3.5:4b 模型

# 测试连接
cd backend
python -c "from llm.ollama_client import llm_client; print('Ollama client initialized')"
```

Expected: `Ollama client initialized`

- [ ] **Step 4: Commit**

```bash
git add backend/llm/
git commit -m "feat: add Ollama LLM client"
```

---

## Task 4: faster-whisper 语音识别

**Files:**
- Create: `backend/stt/__init__.py`
- Create: `backend/stt/whisper_engine.py`

- [ ] **Step 1: 创建 stt 包初始化**

```python
# backend/stt/__init__.py
"""语音识别模块"""
```

- [ ] **Step 2: 实现语音识别引擎**

```python
# backend/stt/whisper_engine.py
"""faster-whisper 语音识别引擎"""
from faster_whisper import WhisperModel
from pathlib import Path
from typing import Optional
import numpy as np
from config import config

class WhisperSTT:
    """faster-whisper 语音识别引擎"""
    
    def __init__(self):
        self.model_size = config.whisper.model_size
        self.device = config.whisper.device
        self.compute_type = config.whisper.compute_type
        self.language = config.whisper.language
        
        # 加载模型
        print(f"Loading Whisper model: {self.model_size} on {self.device}...")
        self.model = WhisperModel(
            self.model_size,
            device=self.device,
            compute_type=self.compute_type
        )
        print("Whisper model loaded successfully")
    
    def transcribe(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        """
        识别音频中的语音
        
        Args:
            audio_data: 音频数据 (numpy array, float32, 范围 -1 到 1)
            sample_rate: 采样率
            
        Returns:
            str: 识别出的文本
        """
        # 确保是 float32
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        # 归一化
        if np.max(np.abs(audio_data)) > 1.0:
            audio_data = audio_data / np.max(np.abs(audio_data))
        
        # 如果是双声道，转为单声道
        if len(audio_data.shape) > 1 and audio_data.shape[1] > 1:
            audio_data = np.mean(audio_data, axis=1)
        
        try:
            # 转录
            segments, info = self.model.transcribe(
                audio_data,
                language=self.language,
                beam_size=5,
                vad_filter=True  # 启用 VAD 过滤静音
            )
            
            # 合并所有片段
            text = "".join([segment.text for segment in segments])
            return text.strip()
            
        except Exception as e:
            raise RuntimeError(f"Whisper transcription error: {str(e)}")
    
    def transcribe_file(self, audio_path: str) -> str:
        """
        识别音频文件
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            str: 识别出的文本
        """
        try:
            segments, info = self.model.transcribe(
                audio_path,
                language=self.language,
                beam_size=5,
                vad_filter=True
            )
            text = "".join([segment.text for segment in segments])
            return text.strip()
        except Exception as e:
            raise RuntimeError(f"Whisper file transcription error: {str(e)}")

# 全局 STT 实例（延迟初始化）
_stt_instance: Optional[WhisperSTT] = None

def get_stt() -> WhisperSTT:
    """获取 STT 实例（首次调用时初始化）"""
    global _stt_instance
    if _stt_instance is None:
        _stt_instance = WhisperSTT()
    return _stt_instance
```

- [ ] **Step 3: Commit**

```bash
git add backend/stt/
git commit -m "feat: add faster-whisper STT engine"
```

---

## Task 5: ChatTTS 语音合成

**Files:**
- Create: `backend/tts/__init__.py`
- Create: `backend/tts/chattts_engine.py`

- [ ] **Step 1: 创建 tts 包初始化**

```python
# backend/tts/__init__.py
"""语音合成模块"""
```

- [ ] **Step 2: 实现语音合成引擎**

```python
# backend/tts/chattts_engine.py
"""ChatTTS 语音合成引擎"""
import ChatTTS
import torch
import torchaudio
import numpy as np
from pathlib import Path
from typing import Optional
from config import config

class ChatTTSEngine:
    """ChatTTS 语音合成引擎"""
    
    def __init__(self):
        self.device = config.chattts.device
        self.speaker_seed = config.chattts.speaker_seed
        self.speed = config.chattts.speed
        self.temperature = config.chattts.temperature
        
        # 加载模型
        print(f"Loading ChatTTS on {self.device}...")
        self.chat = ChatTTS.Chat()
        self.chat.load(compile=False)  # 首次加载可能较慢
        
        # 固定音色
        torch.manual_seed(self.speaker_seed)
        self.speaker_embedding = self.chat.sample_random_speaker()
        
        print("ChatTTS loaded successfully")
    
    def synthesize(self, text: str) -> tuple[np.ndarray, int]:
        """
        合成语音
        
        Args:
            text: 要合成的文本
            
        Returns:
            tuple: (音频数据 numpy array, 采样率)
        """
        if not text.strip():
            raise ValueError("Text is empty")
        
        try:
            # 合成参数
            params_infer = self.chat.InferCodeParams(
                spk_emb=self.speaker_embedding,
                temperature=self.temperature,
                top_p=0.7,
                top_k=20,
            )
            
            params_refine = self.chat.InferRefineParams(
                oral=2,      # 口语化程度 0-10
                laugh=1,     # 笑声 0-10
                breath=1,    # 呼吸声 0-10
            )
            
            # 合成
            wavs = self.chat.infer(
                [text],
                params_infer_code=params_infer,
                params_refine_speech=params_refine,
                stream=False,
            )
            
            # 获取音频数据
            audio = wavs[0]
            
            # 转换为 numpy array
            if isinstance(audio, torch.Tensor):
                audio = audio.cpu().numpy()
            
            # 确保是 float32
            audio = audio.astype(np.float32)
            
            # 归一化到 -1 到 1
            max_val = np.max(np.abs(audio))
            if max_val > 0:
                audio = audio / max_val
            
            # ChatTTS 默认采样率 24000
            sample_rate = 24000
            
            return audio, sample_rate
            
        except Exception as e:
            raise RuntimeError(f"ChatTTS synthesis error: {str(e)}")
    
    def save(self, text: str, output_path: str) -> str:
        """
        合成语音并保存到文件
        
        Args:
            text: 要合成的文本
            output_path: 输出文件路径
            
        Returns:
            str: 保存的文件路径
        """
        audio, sample_rate = self.synthesize(text)
        
        # 转换为 torch tensor
        audio_tensor = torch.from_numpy(audio).unsqueeze(0)  # [1, samples]
        
        # 保存
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        torchaudio.save(
            str(output_path),
            audio_tensor,
            sample_rate
        )
        
        return str(output_path)

# 全局 TTS 实例（延迟初始化）
_tts_instance: Optional[ChatTTSEngine] = None

def get_tts() -> ChatTTSEngine:
    """获取 TTS 实例（首次调用时初始化）"""
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = ChatTTSEngine()
    return _tts_instance
```

- [ ] **Step 3: Commit**

```bash
git add backend/tts/
git commit -m "feat: add ChatTTS TTS engine"
```

---

## Task 6: 音频录制与播放

**Files:**
- Create: `backend/audio/__init__.py`
- Create: `backend/audio/recorder.py`
- Create: `backend/audio/player.py`

- [ ] **Step 1: 创建 audio 包初始化**

```python
# backend/audio/__init__.py
"""音频处理模块"""
```

- [ ] **Step 2: 实现麦克风录音**

```python
# backend/audio/recorder.py
"""麦克风录音模块"""
import sounddevice as sd
import numpy as np
import soundfile as sf
from pathlib import Path
from typing import Optional
from config import config

class AudioRecorder:
    """麦克风录音器"""
    
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        self.sample_rate = sample_rate
        self.channels = channels
        self.recording = False
        self.audio_data: Optional[np.ndarray] = None
    
    def record(self, duration: float = 10.0) -> np.ndarray:
        """
        录制指定时长的音频
        
        Args:
            duration: 录制时长（秒）
            
        Returns:
            np.ndarray: 录制的音频数据
        """
        print(f"Recording for {duration} seconds...")
        
        self.recording = True
        audio = sd.rec(
            frames=int(duration * self.sample_rate),
            samplerate=self.sample_rate,
            channels=self.channels,
            dtype=np.float32
        )
        sd.wait()  # 等待录制完成
        self.recording = False
        
        self.audio_data = audio
        print("Recording finished")
        
        return audio
    
    def record_to_file(self, output_path: str, duration: float = 10.0) -> str:
        """
        录制并保存到文件
        
        Args:
            output_path: 输出文件路径
            duration: 录制时长（秒）
            
        Returns:
            str: 保存的文件路径
        """
        audio = self.record(duration)
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        sf.write(str(output_path), audio, self.sample_rate)
        
        return str(output_path)
    
    def stop(self):
        """停止录制"""
        if self.recording:
            sd.stop()
            self.recording = False

# 全局录音器实例
recorder = AudioRecorder(
    sample_rate=config.sample_rate,
    channels=config.channels
)
```

- [ ] **Step 3: 实现音频播放**

```python
# backend/audio/player.py
"""音频播放模块"""
import sounddevice as sd
import soundfile as sf
import numpy as np
from pathlib import Path
from typing import Optional

class AudioPlayer:
    """音频播放器"""
    
    def __init__(self):
        self.playing = False
    
    def play(self, audio_data: np.ndarray, sample_rate: int = 24000, blocking: bool = True):
        """
        播放音频数据
        
        Args:
            audio_data: 音频数据
            sample_rate: 采样率
            blocking: 是否阻塞等待播放完成
        """
        self.playing = True
        
        # 确保是 float32
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        sd.play(audio_data, sample_rate)
        
        if blocking:
            sd.wait()
            self.playing = False
    
    def play_file(self, file_path: str, blocking: bool = True):
        """
        播放音频文件
        
        Args:
            file_path: 音频文件路径
            blocking: 是否阻塞等待播放完成
        """
        audio_data, sample_rate = sf.read(file_path, dtype=np.float32)
        self.play(audio_data, sample_rate, blocking)
    
    def stop(self):
        """停止播放"""
        sd.stop()
        self.playing = False

# 全局播放器实例
player = AudioPlayer()
```

- [ ] **Step 4: Commit**

```bash
git add backend/audio/
git commit -m "feat: add audio recorder and player"
```

---

## Task 7: FastAPI 主服务

**Files:**
- Create: `backend/main.py`

- [ ] **Step 1: 实现 FastAPI 主服务**

```python
# backend/main.py
"""FastAPI 主服务"""
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pathlib import Path
import tempfile
import uvicorn

from config import config
from llm.ollama_client import llm_client
from stt.whisper_engine import get_stt
from tts.chattts_engine import get_tts
from audio.recorder import recorder
from audio.player import player

# 创建 FastAPI 应用
app = FastAPI(
    title="桌面宠物 AI 后端",
    description="陪伴模式 AI 系统 API",
    version="0.1.0"
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求/响应模型
class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str

class TTSRequest(BaseModel):
    text: str

class TTSResponse(BaseModel):
    audio_path: str

class HealthResponse(BaseModel):
    status: str
    version: str

# API 路由
@app.get("/")
async def root():
    """根路由"""
    return {"message": "桌面宠物 AI 后端", "version": "0.1.0"}

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查"""
    return HealthResponse(status="ok", version="0.1.0")

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    文字对话接口
    
    - 接收用户消息
    - 调用 LLM 生成回复
    - 返回 AI 回复
    """
    try:
        reply = llm_client.chat(request.message)
        return ChatResponse(reply=reply)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat/clear")
async def clear_chat_history():
    """清空对话历史"""
    llm_client.clear_history()
    return {"message": "Chat history cleared"}

@app.get("/chat/history")
async def get_chat_history():
    """获取对话历史"""
    return {"history": llm_client.get_history()}

@app.post("/stt/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    """
    语音识别接口
    
    - 接收音频文件
    - 使用 faster-whisper 识别
    - 返回识别文本
    """
    try:
        # 保存临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # 识别
        stt = get_stt()
        text = stt.transcribe_file(tmp_path)
        
        # 清理临时文件
        Path(tmp_path).unlink()
        
        return {"text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/tts/synthesize", response_model=TTSResponse)
async def synthesize_speech(request: TTSRequest):
    """
    语音合成接口
    
    - 接收文本
    - 使用 ChatTTS 合成语音
    - 返回音频文件路径
    """
    try:
        tts = get_tts()
        
        # 生成临时文件路径
        output_dir = Path(tempfile.gettempdir()) / "pet_ai_tts"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / "response.wav"
        
        # 合成
        tts.save(request.text, str(output_path))
        
        return TTSResponse(audio_path=str(output_path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/voice/chat")
async def voice_chat(file: UploadFile = File(...)):
    """
    语音对话接口（完整流程）
    
    - 接收语音
    - STT 识别
    - LLM 生成回复
    - TTS 合成语音
    - 返回文本和音频
    """
    try:
        # 1. 保存语音文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            content = await file.read()
            tmp.write(content)
            tmp_path = tmp.name
        
        # 2. STT 识别
        stt = get_stt()
        user_text = stt.transcribe_file(tmp_path)
        Path(tmp_path).unlink()
        
        if not user_text.strip():
            raise HTTPException(status_code=400, detail="No speech detected")
        
        # 3. LLM 生成回复
        reply_text = llm_client.chat(user_text)
        
        # 4. TTS 合成
        tts = get_tts()
        output_dir = Path(tempfile.gettempdir()) / "pet_ai_tts"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / "response.wav"
        tts.save(reply_text, str(output_path))
        
        return {
            "user_text": user_text,
            "reply_text": reply_text,
            "audio_path": str(output_path)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/audio/record")
async def record_audio(duration: float = 10.0):
    """
    录音接口
    
    - 录制指定时长的音频
    - 返回音频文件路径
    """
    try:
        output_dir = Path(tempfile.gettempdir()) / "pet_ai_record"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / "recorded.wav"
        
        recorder.record_to_file(str(output_path), duration)
        
        return {"audio_path": str(output_path)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/audio/play")
async def play_audio(file_path: str):
    """
    播放音频接口
    
    - 播放指定音频文件
    """
    try:
        player.play_file(file_path, blocking=True)
        return {"status": "played"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/audio/stop")
async def stop_audio():
    """停止音频播放"""
    player.stop()
    return {"status": "stopped"}

def main():
    """启动服务"""
    print(f"Starting server at {config.host}:{config.port}")
    uvicorn.run(app, host=config.host, port=config.port)

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add backend/main.py
git commit -m "feat: add FastAPI main service"
```

---

## Task 8: 安装依赖与测试

- [ ] **Step 1: 安装 Python 依赖**

```bash
cd backend
pip install -r requirements.txt
```

- [ ] **Step 2: 确保 Ollama 已安装并运行**

```bash
# 检查 Ollama 是否运行
ollama list

# 如果没有 qwen3.5:4b，下载它
ollama pull qwen3.5:4b
```

- [ ] **Step 3: 启动后端服务**

```bash
cd backend
python main.py
```

Expected: 服务启动在 `http://XXX.XX.XX.XX:8000`

- [ ] **Step 4: 测试健康检查**

```bash
curl http://XXX.XX.XX.XX:8000/health
```

Expected: `{"status":"ok","version":"0.1.0"}`

- [ ] **Step 5: 测试文字对话**

```bash
curl -X POST http://XXX.XX.XX.XX:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好呀，Crowl"}'
```

Expected: AI 以Crowl的身份回复

- [ ] **Step 6: Commit**

```bash
git add -A
git commit -m "feat: complete backend implementation"
```

---

## API 接口总结

| 接口 | 方法 | 描述 |
|------|------|------|
| `/` | GET | 根路由 |
| `/health` | GET | 健康检查 |
| `/chat` | POST | 文字对话 |
| `/chat/clear` | POST | 清空对话历史 |
| `/chat/history` | GET | 获取对话历史 |
| `/stt/transcribe` | POST | 语音识别 |
| `/tts/synthesize` | POST | 语音合成 |
| `/voice/chat` | POST | 语音对话（完整流程） |
| `/audio/record` | POST | 录音 |
| `/audio/play` | POST | 播放音频 |
| `/audio/stop` | POST | 停止播放 |

---

## 下一步

后端完成后，接下来需要：
1. 前端集成（Electron + 3D 模型）
2. 语音交互 UI（录音按钮、波形显示）
3. 对话气泡显示
4. 表情/动作联动
