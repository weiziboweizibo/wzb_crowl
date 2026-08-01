"""统一后端配置（部署在服务器上）

管理 LM Studio 模型服务，提供 OpenAI 兼容 API。
深度搜索功能复用主模型（qwen3.6），通过独立 messages 数组实现上下文隔离。
"""
import json
import os
from pathlib import Path
from typing import Optional

# ============================================
# 服务器路径配置
# ============================================
MODELS_DIR = Path("/root/models")
BACKEND_DIR = Path("/root/pet_ai_backend")
LOG_FILE = Path("/root/pet_ai_backend/logs")
DATA_DIR = Path("/root/pet_ai_backend/data")

# LM Studio 安装路径
LMSTUDIO_BIN = "/usr/local/bin/lms"

# ============================================
# 模型定义
# ============================================
# LM Studio 通过模型文件名（不带扩展名）作为模型标识符
# 模型文件放在 /root/models/<model_dir>/<file>.gguf
# LM Studio 默认扫描 /root/models 目录
MODELS = {
    "qwen3.6": {
        "name": "qwen3.6",
        "display_name": "Qwen3.6 35B (IQ4_XS)",
        "description": "主对话模型，支持思考过程和工具调用",
        "model_path": str(MODELS_DIR / "qwen3.6" / "Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"),
        "mmproj_path": str(MODELS_DIR / "qwen3.6" / "mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"),
        "has_mmproj": True,
        "max_model_len": 262144,
        "gpu_memory_utilization": 0.95,
        "max_num_seqs": 64,
        "enable_thinking": False,
        "served_name": "qwen3.6",
        "vram_estimate_gb": 18.5,
        # LM Studio load 参数
        # 注意：RTX 4080 16GB 显存无法同时容纳 35B IQ4_XS 全部层 + 256K 上下文。
        # 之前 context_length=262144 + parallel=4 导致 KV cache 约 4GB，撑满显存崩溃。
        # 现保持 context_length=262144，但 parallel=1（单 slot，KV cache 约 1GB 而非 4GB）。
        # gpu_offload=1.0（max）让 LM Studio 自动决定 GPU 卸载比例（0-1 之间的小数）。
        # 模型权重约 12GB + KV cache 1GB = 13GB，留 3GB 余量，稳定运行。
        "gpu_offload": 1.0,  # 1.0 / "max" 表示让 LM Studio 自动决定 GPU 卸载比例
        "context_length": 262144,
        # 并行 slot 数量（减少 KV cache 占用，从 4 降到 1 是关键优化）
        "parallel": 1,
        # llama.cpp 推理 batch size，较大的 batch 可提升 prompt 处理与生成吞吐
        "batch_size": 512,
        # 是否启用 Flash Attention（llama-server --flash-attn），显著降低显存占用并加速长上下文
        "flash_attention": True,
        # 空闲多久后自动卸载（秒）。LM Studio 要求至少为 1；
        # 实测超过 1 周的 TTL 会导致 llama-server 崩溃，因此使用 604800（7 天）。
        # 配合 periodic_cleanup 中的自动重载机制，可近似实现"常加载"。
        "ttl": 604800,
        # LM Studio 中模型的标识符（load --identifier）
        "identifier": "qwen3.6",
        # lms import 的 user-repo 参数
        "user_repo": "HauhauCS/Qwen3.6",
    },
    "ui-tars": {
        "name": "ui-tars",
        "display_name": "UI-TARS 1.5 7B (Q5_K_S)",
        "description": "视觉操作模型，用于截图分析和 GUI 自动化",
        "model_path": str(MODELS_DIR / "UI-TARS" / "UI-TARS-1.5-7B.Q5_K_S.gguf"),
        "mmproj_path": str(MODELS_DIR / "UI-TARS" / "UI-TARS-1.5-7B.mmproj-Q8_0.gguf"),
        "has_mmproj": True,
        "max_model_len": 16384,
        "gpu_memory_utilization": 0.90,
        "max_num_seqs": 32,
        "enable_thinking": False,
        "served_name": "ui-tars",
        "vram_estimate_gb": 6.0,
        "gpu_offload": 1.0,
        "context_length": 16384,
        "identifier": "ui-tars",
        "user_repo": "bytedance/UI-TARS",
        "role": "vision",
    },
    "qwythos": {
        "name": "qwythos",
        "display_name": "Qwythos-9B-Claude-Mythos-5-1M (Q8_0)",
        # 注：模型原生支持 1M 上下文，但 16GB GPU 加载 Q8_0 权重（~9.5GB）后
        # 剩余显存不足以容纳 1M KV cache，会在 llama-server 启动时 OOM 崩溃
        # （已通过 test_qwythos_ctx.sh 实测验证：ctx=1048576 启动失败，ctx=262144 成功）。
        # 在"保证模型运行稳定不崩溃"的前提下，将上下文降到 262144（256K，仍远超主模型）。
        "description": "Claude Code 工具专用模型，原生支持 1M 上下文（受 16GB 显存限制实际部署 256K），用于大型项目代码生成",
        "model_path": str(MODELS_DIR / "Qwythos" / "Qwythos-9B-Claude-Mythos-5-1M-Q8_0.gguf"),
        "mmproj_path": str(MODELS_DIR / "Qwythos" / "mmproj-Qwythos-9B-Claude-Mythos-5-1M-F16.gguf"),
        "has_mmproj": False,
        "max_model_len": 262144,
        "gpu_memory_utilization": 0.95,
        "max_num_seqs": 1,
        "enable_thinking": False,
        "served_name": "qwythos",
        "vram_estimate_gb": 9.5,
        # 尽可能卸载到 GPU（LM Studio 自动决定层数）
        "gpu_offload": 1.0,
        "context_length": 262144,
        # 单 slot 减少 KV cache 占用
        "parallel": 1,
        "ttl": 604800,
        "identifier": "qwythos",
        "user_repo": "Qwythos/Qwythos-9B-Claude-Mythos-5-1M",
        "role": "claude_code",
    },
}

# ============================================
# 服务配置
# ============================================
API_KEY = "password"
HOST = "XXX.XX.XX.XX"
# 统一后端端口（对外暴露的 OpenAI 兼容 API）
BACKEND_PORT = 9000
# LM Studio 内部端口（统一后端代理到这里）
LMSTUDIO_PORT = 1234
# LM Studio daemon 端口（lms daemon）
LMSTUDIO_DAEMON_PORT = 1234

# LM Studio 启动超时（秒）
LMSTUDIO_STARTUP_TIMEOUT = 300

# ============================================
# SSE 流式响应批策略（针对远程部署优化）
# ============================================
SSE_BATCH_CHAR_THRESHOLD = int(os.environ.get("SSE_BATCH_CHAR_THRESHOLD", "128"))
SSE_BATCH_FLUSH_INTERVAL_MS = float(os.environ.get("SSE_BATCH_FLUSH_INTERVAL_MS", "60"))
SSE_BATCH_MAX_AGE_MS = float(os.environ.get("SSE_BATCH_MAX_AGE_MS", "120"))

# 模型预热（降低首 token 延迟）
LLM_WARMUP_ENABLED = os.environ.get("LLM_WARMUP_ENABLED", "true").lower() in ("1", "true", "yes")
LLM_WARMUP_MAX_TOKENS = int(os.environ.get("LLM_WARMUP_MAX_TOKENS", "2"))
LLM_WARMUP_PROMPT = os.environ.get("LLM_WARMUP_PROMPT", "hi")

# 默认加载的模型
DEFAULT_MODEL = "qwen3.6"
# Claude Code 工具使用的模型（调用 claude_code 时切换到此模型）
CLAUDE_CODE_MODEL = "qwythos"
# 深度搜索复用主模型（通过独立 messages 数组实现上下文隔离，不再需要辅助模型）
# 如需启用独立的搜索辅助模型，可在此指定模型名（需在 MODELS 中定义）
SEARCH_ASSISTANT_MODEL = None  # None 表示复用主模型

# ============================================
# 进程生命周期管理（防止 llama-server 堆积 / 内存泄漏）
# ============================================
# 最大允许的 llama-server 实例数量
# 当前只有主模型（qwen3.6），深度搜索复用主模型不启动新实例
LLAMA_SERVER_MAX_COUNT = 1
# llama-server 总内存（RSS）紧急清理阈值（MB），超过则触发强制清理
# RTX 4080 SUPER 16GB 环境下，单实例正常 RSS 通常 < 10GB；堆积时才会突破此阈值
LLAMA_SERVER_MEMORY_THRESHOLD_MB = 32768

# ============================================
# 文档解析配置（混合工具：服务器端 GPU 解析）
# ============================================
# docling / MinerU 隔离虚拟环境路径（避免主进程被重型依赖污染）
# 服务器部署在 Linux 上，虚拟环境路径为 /root/pet_ai_backend/.doc_parser_venv
DOC_PARSER_VENV_DIR = str(BACKEND_DIR / ".doc_parser_venv")
# docling 源码目录（pip install -e 后可省略，但保留用于 sys.path 回退）
DOCLING_SOURCE_DIR = str(BACKEND_DIR / "docling-main")
# MinerU 源码目录
MINERU_SOURCE_DIR = str(BACKEND_DIR / "MinerU-master")
# 文档解析超时（秒）
DOC_PARSER_TIMEOUT = 300
# HuggingFace 镜像（中国大陆服务器加速）
HF_ENDPOINT = os.environ.get("HF_ENDPOINT", "https://hf-mirror.com")


# ============================================
# 记忆系统配置
# ============================================
MEMORY_CONFIG = {
    "enabled": True,
    "embedding_model": "BAAI/bge-m3",
    "local_model_dir": str(DATA_DIR / "embedding_model"),
    "db_dir": str(DATA_DIR / "memory_db"),
    "retrieval_top_k": 5,
    "max_context_tokens": 1500,
    "dedup_threshold": 0.85,
    "type_weights": {"semantic": 1.2, "episodic": 1.0, "summary": 0.8},
}


# ============================================
# PostgreSQL 数据库配置
# ============================================
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://petuser:password@localhost:5432/petfox")

# ============================================
# SearXNG 搜索引擎配置
# ============================================
SEARXNG_URL = os.environ.get("SEARXNG_URL", "http://XXX.XX.XX.XX:8888")
# 单次搜索结果上限（用户要求扩大到 64）
SEARXNG_MAX_RESULTS = 64
# 深度搜索最大轮次（gemma 模型可调用 web_search 的次数）
DEEP_SEARCH_MAX_ROUNDS = 8
# 深度搜索每轮最大结果数（模型可自定义，不超过 SEARXNG_MAX_RESULTS）
DEEP_SEARCH_DEFAULT_RESULTS = 32

# ============================================
# STT/TTS 配置
# ============================================
WHISPER_MODEL = "base"  # faster-whisper 模型大小
CHATTTS_MODEL_DIR = str(DATA_DIR / "chattts_model")

# ============================================
# OpenClaw 配置
# ============================================
OPENCLAW_CLI_PATH = os.environ.get("OPENCLAW_CLI_PATH", "node")
# openclaw 通过 npm install -g openclaw 安装，实际路径为 /usr/local/lib/node_modules/openclaw/openclaw.mjs
# 也可以通过 /usr/local/bin/openclaw 命令调用
OPENCLAW_SCRIPT = os.environ.get("OPENCLAW_SCRIPT", "/usr/local/lib/node_modules/openclaw/openclaw.mjs")
OPENCLAW_AGENT_ID = os.environ.get("OPENCLAW_AGENT_ID", "main")
OPENCLAW_TIMEOUT = 180  # 秒
# OpenClaw 运行时目录与认证配置（与 openclaw-gateway.service 保持一致）
# Gateway 通过 systemd 启动，OPENCLAW_HOME 指向 /root/openclaw
OPENCLAW_HOME = os.environ.get("OPENCLAW_HOME", "/root/openclaw")
OPENCLAW_STATE_DIR = os.environ.get("OPENCLAW_STATE_DIR", "/root/openclaw/.openclaw/state")
OPENCLAW_CONFIG_PATH = os.environ.get("OPENCLAW_CONFIG_PATH", "/root/openclaw/.openclaw/state/openclaw.json")
# Gateway 认证 token（CLI agent 调用需要 --token 参数）
OPENCLAW_GATEWAY_TOKEN = os.environ.get("OPENCLAW_GATEWAY_TOKEN", "password")

# ============================================
# MCP WebSocket 回调配置
# ============================================
MCP_WS_SECRET = os.environ.get("MCP_WS_SECRET", "password")  # HMAC 签名密钥（与客户端 mcp_ws_client.py 默认值一致）
MCP_CALL_TIMEOUT = 60  # 工具调用超时（秒）

# ============================================
# 服务器日志配置
# ============================================
LOG_DIR = str(BACKEND_DIR / "logs")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
LOG_MAX_BYTES = 5 * 1024 * 1024  # 5MB
LOG_BACKUP_COUNT = 5


def get_model_config(name: str):
    """获取模型配置"""
    return MODELS.get(name)


def list_models():
    """列出所有可用模型"""
    return [
        {
            "name": mcfg["name"],
            "display_name": mcfg["display_name"],
            "description": mcfg["description"],
            "has_mmproj": mcfg["has_mmproj"],
            "max_model_len": mcfg["max_model_len"],
            "vram_estimate_gb": mcfg["vram_estimate_gb"],
            "model_exists": Path(mcfg["model_path"]).exists(),
            "mmproj_exists": Path(mcfg["mmproj_path"]).exists() if mcfg["has_mmproj"] else False,
            "role": mcfg.get("role", "main"),
        }
        for mcfg in MODELS.values()
    ]


def get_search_assistant_model() -> Optional[str]:
    """获取搜索辅助模型名称。

    若 SEARCH_ASSISTANT_MODEL 为 None，则返回主模型（复用主模型进行深度搜索）。
    通过独立 messages 数组实现上下文隔离，不与主对话共享历史。
    """
    name = SEARCH_ASSISTANT_MODEL
    if name and name in MODELS:
        return name
    # 复用主模型（上下文隔离由 deep_search.py 通过独立 messages 数组实现）
    return DEFAULT_MODEL if DEFAULT_MODEL in MODELS else None
