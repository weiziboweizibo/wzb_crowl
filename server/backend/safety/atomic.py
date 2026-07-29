"""原子文件操作。

原理：先写入临时文件，确认写入成功后原子替换目标文件。
在 Windows 上使用 os.replace()（原子操作），在 Unix 上使用 os.rename()。
写入失败时自动清理临时文件，不会损坏原有文件。
"""
import os
import json
import tempfile
from pathlib import Path
from typing import Any, Union
import threading

from .logger import get_logger
from .exceptions import AtomicWriteError

_logger = get_logger("safety.atomic")

# 临时文件后缀
_TMP_SUFFIX = ".tmp.__atomic__"
# 写入锁（按路径加锁，避免并发写入冲突）
_path_locks: dict = {}
_path_locks_guard = threading.Lock()


def _get_lock(path: str) -> threading.Lock:
    """获取路径对应的写入锁。"""
    with _path_locks_guard:
        if path not in _path_locks:
            _path_locks[path] = threading.Lock()
        return _path_locks[path]


def atomic_write(path: Union[str, Path], content: str, encoding: str = "utf-8") -> None:
    """原子写入文本文件。

    Args:
        path: 目标文件路径
        content: 文件内容
        encoding: 编码，默认 utf-8

    Raises:
        AtomicWriteError: 写入失败
    """
    path = str(path)
    lock = _get_lock(path)

    with lock:
        tmp_fd = None
        tmp_path = None
        try:
            # 确保目录存在
            dir_path = os.path.dirname(path)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)

            # 创建临时文件（在同目录下，确保同一文件系统）
            tmp_fd, tmp_path = tempfile.mkstemp(
                dir=dir_path or ".",
                suffix=_TMP_SUFFIX,
                prefix=os.path.basename(path) + ".",
            )

            # 写入内容
            with os.fdopen(tmp_fd, "w", encoding=encoding, newline="") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            tmp_fd = None  # 已关闭

            # 原子替换
            os.replace(tmp_path, path)
            tmp_path = None  # 已替换

        except Exception as e:
            _logger.error("原子写入失败: %s -> %s: %s", path, type(e).__name__, e)
            # 清理临时文件
            if tmp_fd is not None:
                try:
                    os.close(tmp_fd)
                except Exception:
                    pass
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            raise AtomicWriteError(f"原子写入失败: {type(e).__name__}: {e}", path=path, cause=e)


def atomic_write_bytes(path: Union[str, Path], data: bytes) -> None:
    """原子写入二进制文件。"""
    path = str(path)
    lock = _get_lock(path)

    with lock:
        tmp_fd = None
        tmp_path = None
        try:
            dir_path = os.path.dirname(path)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)

            tmp_fd, tmp_path = tempfile.mkstemp(
                dir=dir_path or ".",
                suffix=_TMP_SUFFIX,
                prefix=os.path.basename(path) + ".",
            )

            with os.fdopen(tmp_fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            tmp_fd = None

            os.replace(tmp_path, path)
            tmp_path = None

        except Exception as e:
            _logger.error("原子写入(二进制)失败: %s: %s", path, e)
            if tmp_fd is not None:
                try:
                    os.close(tmp_fd)
                except Exception:
                    pass
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
            raise AtomicWriteError(f"原子写入失败: {type(e).__name__}: {e}", path=path, cause=e)


def atomic_write_json(path: Union[str, Path], data: Any, indent: int = 2, ensure_ascii: bool = False) -> None:
    """原子写入 JSON 文件。"""
    content = json.dumps(data, ensure_ascii=ensure_ascii, indent=indent)
    atomic_write(path, content)


def atomic_read_json(path: Union[str, Path], default: Any = None) -> Any:
    """安全读取 JSON 文件（文件损坏时返回 default）。"""
    path = Path(path)
    if not path.exists():
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as e:
        _logger.warning("JSON 文件损坏，返回默认值: %s: %s", path, e)
        return default
