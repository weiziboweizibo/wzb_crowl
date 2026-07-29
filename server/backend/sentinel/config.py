"""SENTINEL-OSINT 配置

从主后端 config.py 导入路径和密钥，避免硬编码绝对路径。
所有 SENTINEL 专用常量集中在此文件中。
"""
import sys
from pathlib import Path

# 从主后端 config 导入（位于父目录）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg

# ============================================
# 数据目录（复用主后端的 DATA_DIR）
# ============================================
SENTINEL_DATA_DIR = cfg.DATA_DIR / "sentinel"
SENTINEL_DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite 数据库路径
SENTINEL_DB_PATH = SENTINEL_DATA_DIR / "sentinel.db"

# ============================================
# LLM 配置（通过统一后端代理调用 LM Studio）
# ============================================
LLM_BASE_URL = f"http://localhost:{cfg.BACKEND_PORT}"
LLM_API_KEY = cfg.API_KEY
LLM_MODEL = "qwen3.6"
LLM_TIMEOUT = 300.0
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 2000

# ============================================
# SearXNG 配置（服务器上也运行 SearXNG）
# ============================================
SEARXNG_URL = "http://localhost:8888"

# ============================================
# OSINT 工具配置
# ============================================
TOOL_TIMEOUT = 300          # 单个工具执行超时（秒）
MAX_CONCURRENT = 8          # 并发 sub-agent 数（EPYC 96C 可支持更多）
RATE_LIMIT_PER_MIN = 80     # 全局限速

# ============================================
# 调查配置
# ============================================
MAX_REFLECTION_ROUNDS = 2   # 最多补刀轮次
SUB_AGENT_TIMEOUT = 600     # 单个 sub-agent 超时（秒）

# ============================================
# 调查维度 → Sub-Agent 映射
# ============================================
DIMENSION_AGENT_MAP = {
    "账号": "username",
    "邮箱": "email",
    "泄露": "email",
    "域名": "domain",
    "人脸": "face",
    "ClearWeb": "clearweb",
    "clearweb": "clearweb",
    "Clearweb": "clearweb",
}

# 默认覆盖维度（LLM 失败时使用）
DEFAULT_DIMENSIONS = ["账号", "邮箱", "域名", "人脸", "ClearWeb"]

# ============================================
# 多 LLM 实例配置（llama.cpp server 端口分工）
# ============================================
LLM_INSTANCES = {
    "writer":     {"port": 8005, "model": "qwen3-32b",     "gpu": True,  "ctx_size": 16384},
    "supervisor": {"port": 8006, "model": "qwen3-14b",    "gpu": False, "ctx_size": 32768},
    "worker":     {"port": 8007, "model": "qwen3-8b",     "gpu": False, "ctx_size": 32768},
    "vl":         {"port": 8008, "model": "qwen3-vl-8b",  "gpu": True,  "ctx_size": 16384},
}

# ============================================
# Docker 基础设施服务 URL
# ============================================
POSTGRES_DSN = "postgresql://postgres:osint_pass@localhost:5432/osint"
NEO4J_URL = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "osint_pass"
REDIS_URL = "redis://localhost:6379/2"
MILVUS_HOST = "localhost"
MILVUS_PORT = 19530

# ============================================
# OSINT 工具层服务 URL
# ============================================
SPIDERFOOT_URL = "http://localhost:5001"
FLARESOLVERR_URL = "http://localhost:8191"
DUMP_HUB_URL = "http://localhost:8001"
LEAKY_URL = "http://localhost:8002"
ELASTICSEARCH_URL = "http://localhost:9200"

# ============================================
# 多模态服务 URL
# ============================================
COMPREFACE_URL = "http://localhost:3300"
COMPREFACE_API_KEY = ""  # 从环境变量 COMPREFACE_API_KEY 读取
WHISPER_URL = "http://localhost:8100"
CLIP_URL = "http://localhost:8101"

# ============================================
# 合规配置
# ============================================
ETHICAL_GUARDRAILS_ENABLED = True  # 是否启用合规中间件
RATE_LIMIT_PER_CASE = 60           # 每 case 每分钟请求数
CASE_PURGE_DAYS = 90               # 过期 case 清理天数
AUDIT_WORM = True                 # 审计日志 WORM（只追加）

# ============================================
# Celery 配置
# ============================================
CELERY_BROKER_URL = "redis://localhost:6379/0"
CELERY_RESULT_URL = "redis://localhost:6379/1"
CELERY_WORKER_CONCURRENCY = 64     # EPYC 96C 吃 64C
CELERY_RATE_LIMIT = "80/m"         # 全局限速

# ============================================
# VRAG 多跳配置
# ============================================
VRAG_MAX_HOPS = 3                  # VRAG 最多递归跳数
VRAG_ROI_THRESHOLD = 0.7          # ROI 分析阈值
