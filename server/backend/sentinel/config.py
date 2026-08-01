"""SENTINEL-OSINT 閰嶇疆

浠庝富鍚庣 config.py 瀵煎叆璺緞鍜屽瘑閽ワ紝閬垮厤纭紪鐮佺粷瀵硅矾寰勩€?
鎵€鏈?SENTINEL 涓撶敤甯搁噺闆嗕腑鍦ㄦ鏂囦欢涓€?
"""
import sys
from pathlib import Path

# 浠庝富鍚庣 config 瀵煎叆锛堜綅浜庣埗鐩綍锛?
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg

# ============================================
# 鏁版嵁鐩綍锛堝鐢ㄤ富鍚庣鐨?DATA_DIR锛?
# ============================================
SENTINEL_DATA_DIR = cfg.DATA_DIR / "sentinel"
SENTINEL_DATA_DIR.mkdir(parents=True, exist_ok=True)

# SQLite 鏁版嵁搴撹矾寰?
SENTINEL_DB_PATH = SENTINEL_DATA_DIR / "sentinel.db"

# ============================================
# LLM 閰嶇疆锛堥€氳繃缁熶竴鍚庣浠ｇ悊璋冪敤 LM Studio锛?
# ============================================
LLM_BASE_URL = f"http://localhost:{cfg.BACKEND_PORT}"
LLM_API_KEY = cfg.API_KEY
LLM_MODEL = "qwen3.6"
LLM_TIMEOUT = 300.0
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 2000

# ============================================
# SearXNG 閰嶇疆锛堟湇鍔″櫒涓婁篃杩愯 SearXNG锛?
# ============================================
SEARXNG_URL = "http://localhost:8888"

# ============================================
# OSINT 宸ュ叿閰嶇疆
# ============================================
TOOL_TIMEOUT = 300          # 鍗曚釜宸ュ叿鎵ц瓒呮椂锛堢锛?
MAX_CONCURRENT = 8          # 骞跺彂 sub-agent 鏁帮紙EPYC 96C 鍙敮鎸佹洿澶氾級
RATE_LIMIT_PER_MIN = 80     # 鍏ㄥ眬闄愰€?

# ============================================
# 璋冩煡閰嶇疆
# ============================================
MAX_REFLECTION_ROUNDS = 2   # 鏈€澶氳ˉ鍒€杞
SUB_AGENT_TIMEOUT = 600     # 鍗曚釜 sub-agent 瓒呮椂锛堢锛?

# ============================================
# 璋冩煡缁村害 鈫?Sub-Agent 鏄犲皠
# ============================================
DIMENSION_AGENT_MAP = {
    "璐﹀彿": "username",
    "閭": "email",
    "娉勯湶": "email",
    "鍩熷悕": "domain",
    "浜鸿劯": "face",
    "ClearWeb": "clearweb",
    "clearweb": "clearweb",
    "Clearweb": "clearweb",
}

# 榛樿瑕嗙洊缁村害锛圠LM 澶辫触鏃朵娇鐢級
DEFAULT_DIMENSIONS = ["璐﹀彿", "閭", "鍩熷悕", "浜鸿劯", "ClearWeb"]

# ============================================
# 澶?LLM 瀹炰緥閰嶇疆锛坙lama.cpp server 绔彛鍒嗗伐锛?
# ============================================
LLM_INSTANCES = {
    "writer":     {"port": 8005, "model": "qwen3-32b",     "gpu": True,  "ctx_size": 16384},
    "supervisor": {"port": 8006, "model": "qwen3-14b",    "gpu": False, "ctx_size": 32768},
    "worker":     {"port": 8007, "model": "qwen3-8b",     "gpu": False, "ctx_size": 32768},
    "vl":         {"port": 8008, "model": "qwen3-vl-8b",  "gpu": True,  "ctx_size": 16384},
}

# ============================================
# Docker 鍩虹璁炬柦鏈嶅姟 URL
# ============================================
POSTGRES_DSN = "postgresql://postgres:password@localhost:5432/osint"
NEO4J_URL = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "password"
REDIS_URL = "redis://localhost:6379/2"
MILVUS_HOST = "localhost"
MILVUS_PORT = 19530

# ============================================
# OSINT 宸ュ叿灞傛湇鍔?URL
# ============================================
SPIDERFOOT_URL = "http://localhost:5001"
FLARESOLVERR_URL = "http://localhost:8191"
DUMP_HUB_URL = "http://localhost:8001"
LEAKY_URL = "http://localhost:8002"
ELASTICSEARCH_URL = "http://localhost:9200"

# ============================================
# 澶氭ā鎬佹湇鍔?URL
# ============================================
COMPREFACE_URL = "http://localhost:3300"
COMPREFACE_API_KEY = ""  # 浠庣幆澧冨彉閲?COMPREFACE_API_KEY 璇诲彇
WHISPER_URL = "http://localhost:8100"
CLIP_URL = "http://localhost:8101"

# ============================================
# 鍚堣閰嶇疆
# ============================================
ETHICAL_GUARDRAILS_ENABLED = True  # 鏄惁鍚敤鍚堣涓棿浠?
RATE_LIMIT_PER_CASE = 60           # 姣?case 姣忓垎閽熻姹傛暟
CASE_PURGE_DAYS = 90               # 杩囨湡 case 娓呯悊澶╂暟
AUDIT_WORM = True                 # 瀹¤鏃ュ織 WORM锛堝彧杩藉姞锛?

# ============================================
# Celery 閰嶇疆
# ============================================
CELERY_BROKER_URL = "redis://localhost:6379/0"
CELERY_RESULT_URL = "redis://localhost:6379/1"
CELERY_WORKER_CONCURRENCY = 64     # EPYC 96C 鍚?64C
CELERY_RATE_LIMIT = "80/m"         # 鍏ㄥ眬闄愰€?

# ============================================
# VRAG 澶氳烦閰嶇疆
# ============================================
VRAG_MAX_HOPS = 3                  # VRAG 鏈€澶氶€掑綊璺虫暟
VRAG_ROI_THRESHOLD = 0.7          # ROI 鍒嗘瀽闃堝€?
