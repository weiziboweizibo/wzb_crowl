"""统一日志系统。

特性：
- 文件轮转（按大小 5MB × 5 份）
- 级别过滤（DEBUG/INFO/WARNING/ERROR/CRITICAL）
- 同时输出到控制台和文件
- 结构化格式（时间戳 + 级别 + 模块 + 消息）
- 异常自动记录堆栈
- 线程安全
"""
import logging
import logging.handlers
import os
import sys
import threading
from pathlib import Path

# 日志目录（相对于 backend/data/logs/）
_LOG_DIR = Path(__file__).parent.parent / "data" / "logs"

# 全局初始化锁
_init_lock = threading.Lock()
_initialized = False

# 格式
_FORMAT = "%(asctime)s [%(levelname)-7s] [%(name)-20s] %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: str = "INFO"):
    """初始化全局日志配置。只能调用一次。"""
    global _initialized
    with _init_lock:
        if _initialized:
            return
        _initialized = True

        _LOG_DIR.mkdir(parents=True, exist_ok=True)

        log_level = getattr(logging, level.upper(), logging.INFO)

        # 根 logger
        root = logging.getLogger()
        root.setLevel(log_level)

        # 清除已有 handlers（避免 uvicorn 等框架重复添加）
        root.handlers.clear()

        formatter = logging.Formatter(_FORMAT, datefmt=_DATE_FORMAT)

        # 控制台 handler
        console = logging.StreamHandler(sys.stdout)
        console.setLevel(log_level)
        console.setFormatter(formatter)
        root.addHandler(console)

        # 主日志文件（轮转 5MB × 5 份）
        main_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "pet_ai.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        main_file.setLevel(log_level)
        main_file.setFormatter(formatter)
        root.addHandler(main_file)

        # 错误日志文件（仅 ERROR 及以上）
        error_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "pet_ai_error.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        error_file.setLevel(logging.ERROR)
        error_file.setFormatter(formatter)
        root.addHandler(error_file)

        # 崩溃日志文件（仅 CRITICAL）
        crash_file = logging.handlers.RotatingFileHandler(
            _LOG_DIR / "pet_ai_crash.log",
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        crash_file.setLevel(logging.CRITICAL)
        crash_file.setFormatter(formatter)
        root.addHandler(crash_file)

        # 降低第三方库日志级别
        for noisy in ("urllib3", "httpx", "httpcore", "openai", "chromadb"):
            logging.getLogger(noisy).setLevel(logging.WARNING)

        logging.info("=" * 60)
        logging.info("日志系统已初始化 | level=%s | dir=%s", level, _LOG_DIR)
        logging.info("=" * 60)


def get_logger(name: str) -> logging.Logger:
    """获取模块 logger。自动初始化日志系统（如果尚未初始化）。"""
    if not _initialized:
        setup_logging()
    return logging.getLogger(name)


def get_log_dir() -> Path:
    """返回日志目录路径。"""
    return _LOG_DIR


def get_recent_logs(lines: int = 100, level: str = "all") -> list:
    """读取最近的日志行。"""
    log_file = _LOG_DIR / "pet_ai.log"
    if not log_file.exists():
        return []
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            all_lines = f.readlines()
        result = all_lines[-lines:] if len(all_lines) > lines else all_lines
        if level != "all":
            level_upper = level.upper()
            result = [l for l in result if f"[{level_upper}]" in l]
        return result
    except Exception:
        return []


def get_error_logs(lines: int = 50) -> list:
    """读取最近的错误日志。"""
    log_file = _LOG_DIR / "pet_ai_error.log"
    if not log_file.exists():
        return []
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            all_lines = f.readlines()
        return all_lines[-lines:] if len(all_lines) > lines else all_lines
    except Exception:
        return []
