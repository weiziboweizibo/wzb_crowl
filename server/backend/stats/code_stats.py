"""代码结构统计：由 scc 统计语言/行数/复杂度/字节数，lizard 统计函数级复杂度。

迁移自 legacy/backend/stats/code_stats.py：
  - 保留 scc + lizard 双引擎统计
  - 保留文件树构建
  - 缓存到 server/backend/data/code_stats_cache.json
  - 项目根目录基于 __file__ 计算（迁移友好）
  - CodeStats 类封装实例方法，便于按需指定项目根目录
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Tuple

from safety import get_logger

logger = get_logger("stats.code")


def _find_app_root(start: Path) -> Path:
    """向上查找项目根目录。

    优先通过多个项目根目录标志共同定位（避免单个 ARCHITECTURE.md 在其他目录导致误判），
    回退到包含 main.py 的目录，最后使用相对路径兜底。

    兼容两种部署结构：
      - 本地开发：legacy/server/backend/stats/code_stats.py -> legacy/
      - 服务器部署：/root/pet_ai_backend/stats/code_stats.py -> /root/pet_ai_backend
    """
    # 项目根目录标志文件/目录；多个同时存在才认为是根目录，减少误判
    root_markers = [
        "ARCHITECTURE.md",
        "IDENTITY.md",
        "NOTES.md",
        "intro.html",
        "frontend/styles.css",
    ]
    min_markers = 2

    # 1) 优先查找包含至少 min_markers 个根目录标志的目录
    candidates: List[Path] = []
    p = start
    for _ in range(10):
        found = sum(1 for marker in root_markers if (p / marker).exists())
        if found >= min_markers:
            candidates.append(p)
        parent = p.parent
        if parent == p:
            break
        p = parent
    if candidates:
        # 返回最深（最靠近 start）的候选
        return candidates[0]

    # 2) 回退：查找包含 main.py 的目录
    p = start
    for _ in range(10):
        if (p / "main.py").is_file():
            return p
        parent = p.parent
        if parent == p:
            break
        p = parent

    # 3) 兜底：使用原来的相对关系
    return start.parent.parent


_FILE_DIR = Path(__file__).resolve().parent
_APP_ROOT = _find_app_root(_FILE_DIR)
_BACKEND_DIR = _FILE_DIR.parent  # stats 的父目录即 backend 目录
_DEFAULT_PROJECT_ROOT = _APP_ROOT

# 统计结果缓存路径（放在 backend/data，便于权限与日志统一管理）
_CACHE_PATH = _BACKEND_DIR / "data" / "code_stats_cache.json"

# 缓存有效期（5 分钟）
_CACHE_TTL_SECONDS = 5 * 60

# scc 可执行文件路径（Windows 优先使用本地下载的二进制）
_SCC_LOCAL = _APP_ROOT / "backend" / "tools" / "scc.exe"
SCC_CMD = str(_SCC_LOCAL) if _SCC_LOCAL.exists() else (shutil.which("scc") or "scc")


# ~~~~~~~~~~~~ scc 不可用时使用的纯 Python 回退统计 ~~~~~~~~~~~~
_IGNORE_DIRS = {
    ".git", "__pycache__", ".venv", "venv", "env", "node_modules",
    ".openclaw", ".next", "out", "dist", "build", "target", "vendor",
    ".idea", ".vscode", ".mypy_cache", ".pytest_cache", ".tox",
    ".parcel-cache", ".cache", "coverage", "htmlcov", ".egg-info",
    "ai_websearch", "source_zips", "openclaw-main", "docling-main",
    "searxng-master", "MinerU-master", "cc-haha-main", "blockbench-master",
}

_BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".svg",
    ".exe", ".dll", ".so", ".dylib", ".bin", ".dat", ".db", ".sqlite",
    ".zip", ".tar", ".gz", ".bz2", ".xz", ".rar", ".7z",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".mp3", ".mp4", ".wav", ".avi", ".mkv", ".mov",
    ".ttf", ".otf", ".woff", ".woff2", ".eot",
    ".pyc", ".pyo", ".class", ".o", ".obj", ".a", ".lib",
}

_LANG_BY_EXT: Dict[str, str] = {
    ".py": "Python", ".pyw": "Python", ".pyi": "Python",
    ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".jsx": "JSX",
    ".vue": "Vue",
    ".html": "HTML", ".htm": "HTML",
    ".css": "CSS", ".scss": "SCSS", ".less": "Less",
    ".c": "C", ".cpp": "C++", ".cc": "C++", ".cxx": "C++",
    ".h": "C Header", ".hpp": "C++ Header", ".hh": "C++ Header",
    ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin",
    ".cs": "C#", ".go": "Go", ".rs": "Rust", ".swift": "Swift",
    ".rb": "Ruby", ".php": "PHP", ".scala": "Scala",
    ".m": "Objective-C", ".mm": "Objective-C++",
    ".sh": "Shell", ".bash": "Shell", ".zsh": "Shell", ".ps1": "PowerShell",
    ".json": "JSON", ".yaml": "YAML", ".yml": "YAML",
    ".xml": "XML", ".md": "Markdown", ".txt": "Plain Text",
    ".sql": "SQL", ".dockerfile": "Dockerfile",
    ".cppm": "C++", ".ixx": "C++",
}

_LINE_COMMENTS: Dict[str, List[str]] = {
    "Python": ["#"], "JavaScript": ["//"], "TypeScript": ["//"], "JSX": ["//"],
    "Vue": ["//", "#"], "Java": ["//"], "Kotlin": ["//", "#"],
    "C": ["//"], "C++": ["//"], "C Header": ["//"], "C++ Header": ["//"],
    "C#": ["//"], "Go": ["//"], "Rust": ["//"], "Swift": ["//"],
    "Ruby": ["#"], "PHP": ["//", "#"], "Scala": ["//"],
    "Objective-C": ["//"], "Objective-C++": ["//"],
    "Shell": ["#"], "PowerShell": ["#"],
    "YAML": ["#"], "Dockerfile": ["#"], "SQL": ["--"],
}

_BLOCK_COMMENTS: Dict[str, List[Tuple[str, str]]] = {
    "Python": [("'''", "'''"), ('"""', '"""')],
    "JavaScript": [("/*", "*/")], "TypeScript": [("/*", "*/")], "JSX": [("/*", "*/")],
    "Vue": [("/*", "*/"), ("<!--", "-->")],
    "Java": [("/*", "*/")], "Kotlin": [("/*", "*/")],
    "C": [("/*", "*/")], "C++": [("/*", "*/")], "C Header": [("/*", "*/")], "C++ Header": [("/*", "*/")],
    "C#": [("/*", "*/")], "Go": [("/*", "*/")], "Rust": [("/*", "*/")],
    "Swift": [("/*", "*/")], "PHP": [("/*", "*/")], "Scala": [("/*", "*/")],
    "Objective-C": [("/*", "*/")], "Objective-C++": [("/*", "*/")],
    "HTML": [("<!--", "-->")], "XML": [("<!--", "-->")],
}

_MAX_FILE_BYTES = 5 * 1024 * 1024


def _detect_language(file_path: Path) -> str:
    """根据扩展名和文件名识别语言。"""
    name_lower = file_path.name.lower()
    if name_lower == "dockerfile":
        return "Dockerfile"
    return _LANG_BY_EXT.get(file_path.suffix.lower(), "Unknown")


def _count_lines(path: Path, lang: str) -> Dict[str, int]:
    """统计单个文件的行数（代码/注释/空行）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    except Exception:
        return {"lines": 0, "code": 0, "comment": 0, "blank": 0}

    total = len(lines)
    blank = 0
    comment = 0
    code = 0

    line_markers = _LINE_COMMENTS.get(lang, [])
    block_pairs = _BLOCK_COMMENTS.get(lang, [])
    in_block = False
    block_end = ""

    for raw in lines:
        line = raw.rstrip("\n\r")
        stripped = line.strip()
        if not stripped:
            blank += 1
            continue

        if in_block:
            comment += 1
            if block_end in line:
                in_block = False
            continue

        # 单行注释
        is_comment = False
        for marker in line_markers:
            if stripped.startswith(marker):
                is_comment = True
                break
        if is_comment:
            comment += 1
            continue

        # 块注释开始
        block_started = False
        for start, end in block_pairs:
            if start in line:
                in_block = True
                block_end = end
                block_started = True
                # 如果同一行也包含结束标记，则直接结束
                if end in line and line.find(end) > line.find(start):
                    in_block = False
                break
        if block_started:
            comment += 1
            continue

        code += 1

    return {
        "lines": total,
        "code": code,
        "comment": comment,
        "blank": blank,
    }


def _scc_fallback(project_root: Path) -> List[Dict[str, Any]]:
    """scc 不可用时使用的纯 Python 统计，返回与 scc --by-file 兼容的结构。"""
    logger.info(f"[code_stats] scc 不可用，使用纯 Python 回退统计: {project_root}")
    files_by_lang: Dict[str, List[Dict[str, Any]]] = {}

    for root, dirs, files in os.walk(project_root):
        # 跳过忽略目录
        dirs[:] = [d for d in dirs if d not in _IGNORE_DIRS]

        for filename in files:
            file_path = Path(root) / filename
            rel = _normalize_sep(str(file_path.relative_to(project_root)))
            suffix = file_path.suffix.lower()
            if suffix in _BINARY_EXTENSIONS:
                continue
            try:
                size = file_path.stat().st_size
            except Exception:
                continue
            if size > _MAX_FILE_BYTES:
                continue

            lang = _detect_language(file_path)
            counts = _count_lines(file_path, lang)
            if counts["lines"] == 0 and size == 0:
                continue

            file_info = {
                "Location": rel,
                "Filename": filename,
                "Language": lang,
                "Lines": counts["lines"],
                "Code": counts["code"],
                "Comment": counts["comment"],
                "Blank": counts["blank"],
                "Complexity": 0,
                "Bytes": size,
            }
            files_by_lang.setdefault(lang, []).append(file_info)

    result: List[Dict[str, Any]] = []
    for lang_name in sorted(files_by_lang):
        files = files_by_lang[lang_name]
        result.append({
            "Name": lang_name,
            "Lines": sum(f["Lines"] for f in files),
            "Code": sum(f["Code"] for f in files),
            "Comment": sum(f["Comment"] for f in files),
            "Blank": sum(f["Blank"] for f in files),
            "Complexity": 0,
            "Count": len(files),
            "WeightedComplexity": 0,
            "Files": files,
            "Bytes": sum(f["Bytes"] for f in files),
        })
    return result

# lizard 只分析这些扩展名的代码文件
LIZARD_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh",
    ".java", ".cs", ".go", ".rs", ".swift", ".kt", ".kts",
    ".rb", ".php", ".scala", ".m", ".mm",
}

# lizard 分批与超时配置
LIZARD_TIMEOUT = 600          # 全部分析总超时（秒）
LIZARD_BATCH_SIZE = 500       # 每批文件数
LIZARD_WORKERS = 4            # 并发线程数

# 尝试导入 lizard，未安装时给出清晰错误
try:
    import lizard  # type: ignore
    LIZARD_AVAILABLE = True
except Exception:
    LIZARD_AVAILABLE = False
    lizard = None  # type: ignore


def _is_lizard_file(rel_path: str) -> bool:
    """判断文件扩展名是否属于 lizard 支持的代码文件。"""
    return Path(rel_path).suffix.lower() in LIZARD_EXTENSIONS


def _normalize_sep(path_str: str) -> str:
    """统一路径分隔符为正斜杠，便于跨平台处理。"""
    return path_str.replace("\\", "/")


def _file_mtime(abs_path: Path) -> str:
    """获取文件修改时间字符串。"""
    try:
        ts = abs_path.stat().st_mtime
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


def _human_size(size_bytes: int) -> str:
    """字节数转人类可读字符串。"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    size = size_bytes / 1024
    for unit in ("KB", "MB", "GB", "TB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"


class CodeStats:
    """代码统计器

    使用 scc + lizard 双引擎统计项目代码：
      - scc: 按文件/语言统计行数、代码、注释、复杂度
      - lizard: 函数级复杂度分析

    统计结果会缓存到 data/code_stats_cache.json，5 分钟内直接读缓存。
    """

    def __init__(self, project_root: Path = None, cache_ttl: int = _CACHE_TTL_SECONDS):
        """
        Args:
            project_root: 项目根目录，默认为 legacy/ 目录
            cache_ttl: 缓存有效期（秒），默认 5 分钟
        """
        self.project_root = Path(project_root) if project_root else _DEFAULT_PROJECT_ROOT
        self.cache_path = _CACHE_PATH
        self.cache_ttl = cache_ttl
        self._lock = threading.Lock()
        self._last_refresh_ts: float = 0.0
        self._scc_available: bool = True

    def _run_scc(self) -> List[Dict[str, Any]]:
        """调用 scc 获取按文件统计的 JSON 数据；scc 不可用时回退到纯 Python 统计。"""
        # 预先检查 scc 是否真正可执行
        scc_ok = False
        try:
            test_proc = subprocess.run(
                [SCC_CMD, "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=10,
            )
            scc_ok = test_proc.returncode == 0 and "scc" in (test_proc.stdout + test_proc.stderr).lower()
        except Exception as e:
            logger.warning(f"[code_stats] 检查 scc 可用性失败: {type(e).__name__}: {e}")
            scc_ok = False

        if not scc_ok:
            logger.warning(f"[code_stats] scc 不可用 ({SCC_CMD})，使用纯 Python 回退统计")
            self._scc_available = False
            return _scc_fallback(self.project_root)

        logger.info(f"[code_stats] 调用 scc: cwd={self.project_root}")
        proc = subprocess.run(
            [SCC_CMD, "--by-file", "--format", "json", "--no-cocomo", "."],
            cwd=str(self.project_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=180,
        )
        if proc.returncode != 0:
            err = proc.stderr.strip() or f"scc 退出码 {proc.returncode}"
            logger.warning(f"[code_stats] scc 执行失败: {err}，使用纯 Python 回退统计")
            self._scc_available = False
            return _scc_fallback(self.project_root)
        if not proc.stdout.strip():
            return []
        self._scc_available = True
        return json.loads(proc.stdout)

    def _build_tree(self, files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """把扁平文件列表构建成可折叠的文件树。"""
        root: Dict[str, Any] = {
            "name": self.project_root.name or "project",
            "type": "dir",
            "children": {},
        }
        for f in files:
            parts = _normalize_sep(f["relative"]).split("/")
            node = root
            for i, part in enumerate(parts):
                if not part:
                    continue
                if i == len(parts) - 1:
                    node["children"][part] = {
                        "name": part,
                        "type": "file",
                        **f,
                    }
                else:
                    if part not in node["children"]:
                        node["children"][part] = {
                            "name": part,
                            "type": "dir",
                            "children": {},
                        }
                    node = node["children"][part]
        return root

    def _lizard_batch(self, abs_paths: List[str]) -> Dict[str, Dict[str, Any]]:
        """分析一批文件的 lizard 复杂度。"""
        result: Dict[str, Dict[str, Any]] = {}
        for lf in lizard.analyze(abs_paths):
            raw = lf.filename
            rel = raw
            try:
                rel = str(Path(raw).relative_to(self.project_root))
            except ValueError:
                rel = _normalize_sep(raw)
            rel = _normalize_sep(rel)
            max_ccn = max(
                (fn.cyclomatic_complexity for fn in lf.function_list),
                default=0,
            )
            result[rel] = {
                "avg_cyclomatic": round(lf.average_cyclomatic_complexity, 2),
                "max_cyclomatic": max_ccn,
                "functions": len(lf.function_list),
            }
        return result

    def _run_lizard(self, file_paths: List[str]) -> Dict[str, Dict[str, Any]]:
        """多线程分批调用 lizard 分析代码文件。"""
        if not LIZARD_AVAILABLE or not file_paths:
            return {"_error": "lizard 未安装或无可分析文件"}

        code_paths = [p for p in file_paths if _is_lizard_file(p)]
        if not code_paths:
            return {"_error": "没有 lizard 支持的代码文件"}

        abs_paths_all = [str(self.project_root / p) for p in code_paths]
        abs_paths_all = [p for p in abs_paths_all if os.path.isfile(p)]
        if not abs_paths_all:
            return {}

        batches = [
            abs_paths_all[i:i + LIZARD_BATCH_SIZE]
            for i in range(0, len(abs_paths_all), LIZARD_BATCH_SIZE)
        ]

        result: Dict[str, Dict[str, Any]] = {}
        batch_errors: List[str] = []

        try:
            with ThreadPoolExecutor(max_workers=LIZARD_WORKERS) as executor:
                futures = [executor.submit(self._lizard_batch, batch) for batch in batches]
                done, not_done = wait(futures, timeout=LIZARD_TIMEOUT)

                for future in done:
                    try:
                        batch_result = future.result()
                        result.update(batch_result)
                    except Exception as e:
                        batch_errors.append(f"{type(e).__name__}: {e}")

                for future in not_done:
                    future.cancel()

                if not_done:
                    return {
                        "_error": (
                            f"lizard 分析部分超时（总超时 {LIZARD_TIMEOUT} 秒），"
                            f"已完成 {len(result)} / {len(code_paths)} 个代码文件"
                        )
                    }
        except Exception as e:
            return {"_error": f"lizard 分析失败: {type(e).__name__}: {e}"}

        if batch_errors and not result:
            return {"_error": f"lizard 分析失败: {batch_errors[0]}"}
        return result

    def get_code_stats(self) -> Dict[str, Any]:
        """实时统计并返回语言、文件树、复杂度等数据。"""
        scc_data = self._run_scc()

        languages: List[Dict[str, Any]] = []
        file_entries: List[Dict[str, Any]] = []
        scc_file_paths: List[str] = []

        for lang in scc_data:
            lang_name = lang.get("Name", "Unknown")
            languages.append({
                "name": lang_name,
                "lines": lang.get("Lines", 0),
                "code": lang.get("Code", 0),
                "comment": lang.get("Comment", 0),
                "blank": lang.get("Blank", 0),
                "complexity": lang.get("Complexity", 0),
                "weighted_complexity": lang.get("WeightedComplexity", 0),
                "files": lang.get("Count", 0),
                "bytes": lang.get("Bytes", 0),
            })
            for f in lang.get("Files", []):
                rel = _normalize_sep(f.get("Location", ""))
                if not rel:
                    continue
                abs_path = self.project_root / rel
                scc_bytes = f.get("Bytes", 0)
                if not scc_bytes:
                    try:
                        scc_bytes = abs_path.stat().st_size
                    except Exception:
                        pass
                file_entries.append({
                    "relative": rel,
                    "language": f.get("Language", lang_name),
                    "lines": f.get("Lines", 0),
                    "code": f.get("Code", 0),
                    "complexity_scc": f.get("Complexity", 0),
                    "bytes": scc_bytes,
                    "modified": _file_mtime(abs_path),
                })
                scc_file_paths.append(rel)

        # lizard 函数级复杂度统计
        complexity = self._run_lizard(scc_file_paths)
        has_complexity_error = "_error" in complexity

        # 合并 lizard 复杂度到文件条目
        lang_lizard_complexity: Dict[str, int] = {}
        total_complexity_lizard = 0
        for f in file_entries:
            rel = f["relative"]
            c = complexity.get(rel)
            if c and not has_complexity_error:
                f["complexity"] = c["avg_cyclomatic"]
            else:
                f["complexity"] = f.get("complexity_scc", 0)
            lang_name = f.get("language", "Unknown")
            ccn = f["complexity"] or 0
            lang_lizard_complexity[lang_name] = lang_lizard_complexity.get(lang_name, 0) + int(ccn)
            total_complexity_lizard += int(ccn)

        # 用 lizard 复杂度替换 languages 中的 scc 复杂度
        for l in languages:
            lang_name = l.get("name", "Unknown")
            l["complexity_scc"] = l.get("complexity", 0)
            l["complexity"] = lang_lizard_complexity.get(lang_name, 0)

        tree = self._build_tree(file_entries)

        result = {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "project_root": str(self.project_root),
            "scc_available": self._scc_available,
            "lizard_available": LIZARD_AVAILABLE and not has_complexity_error,
            "lizard_error": complexity.get("_error") if has_complexity_error else None,
            "total_files": len(file_entries),
            "total_lines": sum(l["lines"] for l in languages),
            "total_code": sum(l["code"] for l in languages),
            "total_comment": sum(l["comment"] for l in languages),
            "total_blank": sum(l["blank"] for l in languages),
            "total_complexity_scc": sum(l.get("complexity_scc", 0) for l in languages),
            "total_complexity_lizard": total_complexity_lizard,
            "total_bytes": sum(l["bytes"] for l in languages),
            "languages": languages,
            "tree": tree,
        }

        # 保存到缓存文件
        self._save_cache(result)
        self._last_refresh_ts = time.time()
        logger.info(
            f"[code_stats] 统计完成: {result['total_files']} 文件, "
            f"{result['total_lines']} 行, {len(languages)} 种语言"
        )
        return result

    def _save_cache(self, data: Dict[str, Any]) -> None:
        """保存统计结果到缓存文件。"""
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            logger.info(f"[code_stats] 缓存已保存: {self.cache_path}")
        except Exception as e:
            logger.warning(f"[code_stats] 保存缓存失败: {type(e).__name__}: {e}")

    def get_cached_stats(self) -> Dict[str, Any]:
        """读取缓存的统计结果（缓存过期返回空 dict）。"""
        try:
            if not self.cache_path.exists():
                return {}
            # 检查缓存有效期
            cache_mtime = self.cache_path.stat().st_mtime
            if time.time() - cache_mtime > self.cache_ttl:
                logger.info(f"[code_stats] 缓存已过期（> {self.cache_ttl}s），需重新统计")
                return {}
            with open(self.cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            data["cached"] = True
            data["cache_age_seconds"] = int(time.time() - cache_mtime)
            return data
        except Exception as e:
            logger.warning(f"[code_stats] 读取缓存失败: {type(e).__name__}: {e}")
            return {}

    def refresh_stats_cache(self) -> Dict[str, Any]:
        """触发一次实时统计并保存缓存，返回统计结果。"""
        logger.info("[code_stats] 开始重新统计代码结构...")
        result = self.get_code_stats()
        logger.info(
            f"[code_stats] 统计完成: {result.get('total_files', 0)} 文件, "
            f"{result.get('total_lines', 0)} 行"
        )
        return result


# 全局单例（默认项目根目录为 legacy/）
_default_instance: CodeStats | None = None
_default_lock = threading.Lock()


def _get_default() -> CodeStats:
    """获取默认 CodeStats 实例。"""
    global _default_instance
    if _default_instance is None:
        with _default_lock:
            if _default_instance is None:
                _default_instance = CodeStats()
    return _default_instance


# 模块级便捷函数（保持与 legacy 兼容）
def get_code_stats() -> Dict[str, Any]:
    """实时统计并返回代码结构数据。"""
    return _get_default().get_code_stats()


def get_cached_stats() -> Dict[str, Any]:
    """读取缓存的统计结果（缓存过期返回空 dict）。"""
    return _get_default().get_cached_stats()


def refresh_stats_cache() -> Dict[str, Any]:
    """触发一次实时统计并保存缓存，返回统计结果。"""
    return _get_default().refresh_stats_cache()
