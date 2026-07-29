"""文件操作与文档解析工具

提供给 LLM 使用的工具集：
  - read_file: 读取文件内容
  - list_directory: 列出目录内容
  - create_file: 创建或覆盖文件
  - edit_file: 编辑文件（替换文本片段）
  - delete_file: 删除文件或文件夹（需要用户确认）
  - parse_document: 解析文档（MinerU 优先，docling 回退）
  - office_cli: 通过 OfficeCLI 操作 Office 文档（.docx/.xlsx/.pptx）

工具通过 MCP 协议注册，由 desktop_action_server.py 合并到 TOOL_SCHEMAS / TOOL_IMPLEMENTATIONS。
"""
import os
import sys
import json
import shlex
import shutil
import subprocess
import tempfile
import traceback
from pathlib import Path
from typing import Any, Dict, List, Optional

# 统一日志系统（与 main.py 一致）
from safety.logger import get_logger
# 服务器端统一配置（路径、超时等）
import config as _server_cfg

logger = get_logger("file_tools")


# ============================================
# 安全路径检查
# ============================================

# 服务器端项目根目录
# 兼容两种目录结构：
#   本地: server/backend/mcp/file_tools.py  → 上三级是 server/
#   服务器: /root/pet_ai_backend/mcp/file_tools.py  → 上两级是 /root/pet_ai_backend/
# 通过检测 config.py 位置自动判断
_PROJECT_ROOT_CANDIDATE_3 = Path(__file__).resolve().parent.parent.parent  # 上三级
_PROJECT_ROOT_CANDIDATE_2 = Path(__file__).resolve().parent.parent          # 上两级
# 优先选择包含 config.py 的目录（更准确的判断）
if (_PROJECT_ROOT_CANDIDATE_2 / "config.py").exists():
    _PROJECT_ROOT = _PROJECT_ROOT_CANDIDATE_2.resolve()
elif (_PROJECT_ROOT_CANDIDATE_3 / "config.py").exists():
    _PROJECT_ROOT = _PROJECT_ROOT_CANDIDATE_3.resolve()
elif (_PROJECT_ROOT_CANDIDATE_3 / "backend" / "config.py").exists():
    # 本地结构: server/backend/config.py
    _PROJECT_ROOT = _PROJECT_ROOT_CANDIDATE_3.resolve()
else:
    # 默认使用上两级（服务器结构）
    _PROJECT_ROOT = _PROJECT_ROOT_CANDIDATE_2.resolve()

# OfficeCLI 仅在客户端可用，服务器端不需要（保留路径常量但不会存在）
_OFFICECLI_PATH = _PROJECT_ROOT / "OfficeCLI-main" / "officecli-win-x64.exe"
_OFFICECLI_SKILL_PATH = _PROJECT_ROOT / "OfficeCLI-main" / "SKILL.md"

# OfficeCLI 命令最大输出长度（避免超大输出打爆 LLM 上下文）
_OFFICECLI_MAX_OUTPUT = 64 * 1024  # 64KB

# OfficeCLI 命令超时（秒）
_OFFICECLI_TIMEOUT = 180

# 允许操作的扩展名（读取和创建文件时限制）
_ALLOWED_TEXT_EXTS = {
    '.txt', '.md', '.py', '.js', '.json', '.yaml', '.yml', '.toml',
    '.html', '.css', '.xml', '.csv', '.tsv', '.log', '.ini', '.cfg',
    '.sh', '.bat', '.ps1', '.sql', '.java', '.c', '.cpp', '.h',
    '.go', '.rs', '.rb', '.php', '.vue', '.jsx', '.tsx', '.ts',
    '.r', '.lua', '.pl', '.swift', '.kt', '.scala', '.dart',
    '.gitignore', '.dockerignore', '.env', '.conf', '.properties',
    '.svg', '.graphml', '.tex', '.bib', '.rst', '.adoc',
}

# 单次读取最大行数
MAX_READ_LINES = 3000
# 单次读取最大字节数
MAX_READ_BYTES = 512 * 1024  # 512KB


def _safe_path(path: str) -> Path:
    """将路径规范化并返回绝对路径。

    支持绝对路径和相对路径（相对于项目根目录）。
    不再限制必须在项目目录内，但仍会解析为真实绝对路径，
    防止路径遍历（如 ../../../etc/passwd 被解析为真实路径）。

    清理规则：
      - 去除首尾空白字符（空格、换行、制表符等）
      - 去除首尾的引号（" 或 '），兼容 LLM 有时会把路径用引号包裹的情况
      - 使用 os.path.normpath 规范化反斜杠/斜杠
    """
    if not isinstance(path, str):
        path = str(path)
    # 去除首尾空白和常见引号
    path = path.strip().strip('"').strip("'")
    # 规范化路径分隔符，处理 Windows 上混用 \ 和 / 的情况
    path = os.path.normpath(path)
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = _PROJECT_ROOT / p
    p = p.resolve()
    return p


def _is_text_file(path: Path) -> bool:
    """判断是否是文本文件（按扩展名）"""
    if path.suffix == '' and path.name in ['.gitignore', '.dockerignore', '.env']:
        return True
    return path.suffix.lower() in _ALLOWED_TEXT_EXTS


# ============================================
# 工具实现
# ============================================

def _read_file(path: str = "", max_lines: int = 2000) -> Dict[str, Any]:
    """读取文件内容"""
    logger.info(f"[read_file] 开始读取: path={path!r}, max_lines={max_lines}")
    try:
        p = _safe_path(path)
        if not p.exists():
            logger.warning(f"[read_file] 文件不存在: {p}")
            return {"error": f"文件不存在: {path}"}
        if p.is_dir():
            logger.warning(f"[read_file] 路径是目录: {p}")
            return {"error": f"路径是目录，不是文件: {path}"}
        if not _is_text_file(p):
            logger.warning(f"[read_file] 不支持的文件类型: {p.suffix}")
            return {"error": f"不支持的文件类型: {p.suffix}（仅支持文本文件）"}

        size = p.stat().st_size
        if size > MAX_READ_BYTES:
            logger.warning(f"[read_file] 文件过大: {size} 字节")
            return {"error": f"文件过大（{size} 字节），最大支持 {MAX_READ_BYTES} 字节"}

        encoding = 'utf-8'
        try:
            content = p.read_text(encoding=encoding)
        except UnicodeDecodeError:
            encoding = 'gbk'
            try:
                content = p.read_text(encoding=encoding)
            except UnicodeDecodeError:
                content = p.read_text(encoding='utf-8', errors='replace')
                encoding = 'utf-8 (with replacement)'

        lines = content.split('\n')
        total_lines = len(lines)
        actual_max = min(max_lines or MAX_READ_LINES, MAX_READ_LINES)
        truncated = False
        if total_lines > actual_max:
            lines = lines[:actual_max]
            truncated = True

        logger.info(
            f"[read_file] 读取成功: path={p}, lines={min(total_lines, actual_max)}/{total_lines}, "
            f"truncated={truncated}"
        )
        return {
            "path": str(p),
            "content": '\n'.join(lines),
            "lines": min(total_lines, actual_max),
            "total_lines": total_lines,
            "truncated": truncated,
            "encoding": encoding,
            "size_bytes": size,
        }
    except PermissionError as e:
        logger.error(f"[read_file] 权限错误: {e}")
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"[read_file] 读取文件失败: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"读取文件失败: {type(e).__name__}: {str(e)}"}


def _list_directory(path: str = ".") -> Dict[str, Any]:
    """列出目录内容"""
    logger.info(f"[list_directory] 开始列出: path={path!r}")
    try:
        p = _safe_path(path)
        if not p.exists():
            logger.warning(f"[list_directory] 目录不存在: {p}")
            return {"error": f"目录不存在: {path}"}
        if not p.is_dir():
            logger.warning(f"[list_directory] 路径不是目录: {p}")
            return {"error": f"路径不是目录: {path}"}

        items = []
        for entry in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            try:
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "type": "directory" if entry.is_dir() else "file",
                    "size": stat.st_size if entry.is_file() else 0,
                    "ext": entry.suffix if entry.is_file() else "",
                })
            except (PermissionError, OSError):
                items.append({"name": entry.name, "type": "unknown", "error": "无法访问"})

        logger.info(f"[list_directory] 列出成功: path={p}, total={len(items)}")
        return {
            "path": str(p),
            "items": items,
            "total": len(items),
        }
    except PermissionError as e:
        logger.error(f"[list_directory] 权限错误: {e}")
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"[list_directory] 列出目录失败: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"列出目录失败: {type(e).__name__}: {str(e)}"}


def _create_file(path: str = "", content: str = "") -> Dict[str, Any]:
    """创建或覆盖文件"""
    logger.info(f"[create_file] 开始创建: path={path!r}, content_len={len(content)}")
    try:
        p = _safe_path(path)
        if p.exists() and p.is_dir():
            logger.warning(f"[create_file] 路径已存在且是目录: {p}")
            return {"error": f"路径已存在且是目录: {path}"}

        if not _is_text_file(p):
            logger.warning(f"[create_file] 不支持的文件类型: {p.suffix}")
            return {"error": f"不支持的文件类型: {p.suffix}"}

        # 自动创建父目录
        p.parent.mkdir(parents=True, exist_ok=True)

        existed = p.exists()
        p.write_text(content, encoding='utf-8')
        size = p.stat().st_size
        lines = content.count('\n') + (1 if content and not content.endswith('\n') else 0)

        logger.info(f"[create_file] 创建成功: path={p}, action={'overwritten' if existed else 'created'}")
        return {
            "path": str(p),
            "action": "overwritten" if existed else "created",
            "size_bytes": size,
            "lines": lines,
        }
    except PermissionError as e:
        logger.error(f"[create_file] 权限错误: {e}")
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"[create_file] 创建文件失败: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"创建文件失败: {type(e).__name__}: {str(e)}"}


def _edit_file(path: str = "", old_string: str = "", new_string: str = "") -> Dict[str, Any]:
    """编辑文件：替换文件中的文本片段"""
    logger.info(f"[edit_file] 开始编辑: path={path!r}, old_len={len(old_string)}, new_len={len(new_string)}")
    try:
        p = _safe_path(path)
        if not p.exists():
            logger.warning(f"[edit_file] 文件不存在: {p}")
            return {"error": f"文件不存在: {path}"}
        if p.is_dir():
            logger.warning(f"[edit_file] 路径是目录: {p}")
            return {"error": f"路径是目录，不是文件: {path}"}
        if not _is_text_file(p):
            logger.warning(f"[edit_file] 不支持的文件类型: {p.suffix}")
            return {"error": f"不支持的文件类型: {p.suffix}"}

        if not old_string:
            logger.warning("[edit_file] old_string 为空")
            return {"error": "old_string 不能为空"}

        try:
            content = p.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            try:
                content = p.read_text(encoding='gbk')
            except UnicodeDecodeError:
                content = p.read_text(encoding='utf-8', errors='replace')

        count = content.count(old_string)
        if count == 0:
            logger.warning("[edit_file] 未找到要替换的文本")
            return {"error": "未找到要替换的文本", "hint": "请检查 old_string 是否与文件内容完全匹配（包括空格和缩进）"}

        new_content = content.replace(old_string, new_string)
        p.write_text(new_content, encoding='utf-8')

        logger.info(f"[edit_file] 编辑成功: path={p}, replacements={count}")
        return {
            "path": str(p),
            "replacements": count,
            "size_bytes": p.stat().st_size,
        }
    except PermissionError as e:
        logger.error(f"[edit_file] 权限错误: {e}")
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"[edit_file] 编辑文件失败: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"编辑文件失败: {type(e).__name__}: {str(e)}"}


def _delete_file(path: str = "", confirm: bool = False) -> Dict[str, Any]:
    """删除文件或文件夹（需要用户确认）"""
    logger.info(f"[delete_file] 开始删除: path={path!r}, confirm={confirm}")
    try:
        p = _safe_path(path)
        if not p.exists():
            logger.warning(f"[delete_file] 路径不存在: {p}")
            return {"error": f"路径不存在: {path}"}

        if not confirm:
            is_dir = p.is_dir()
            # 计算大小信息
            if is_dir:
                try:
                    size = sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
                    file_count = sum(1 for f in p.rglob('*') if f.is_file())
                except Exception:
                    size = 0
                    file_count = 0
                logger.info(f"[delete_file] 等待确认删除目录: {p}, files={file_count}")
                return {
                    "needs_confirmation": True,
                    "path": str(p),
                    "type": "directory",
                    "file_count": file_count,
                    "total_size_bytes": size,
                    "message": f"即将删除目录 {p}（含 {file_count} 个文件），需要用户确认",
                }
            else:
                size = p.stat().st_size
                logger.info(f"[delete_file] 等待确认删除文件: {p}, size={size}")
                return {
                    "needs_confirmation": True,
                    "path": str(p),
                    "type": "file",
                    "total_size_bytes": size,
                    "message": f"即将删除文件 {p}（{size} 字节），需要用户确认",
                }

        # 执行删除
        if p.is_dir():
            shutil.rmtree(p)
            logger.info(f"[delete_file] 目录已删除: {p}")
            return {"path": str(p), "deleted": True, "type": "directory"}
        else:
            p.unlink()
            logger.info(f"[delete_file] 文件已删除: {p}")
            return {"path": str(p), "deleted": True, "type": "file"}
    except PermissionError as e:
        logger.error(f"[delete_file] 权限错误: {e}")
        return {"error": str(e)}
    except Exception as e:
        logger.error(f"[delete_file] 删除失败: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"删除失败: {type(e).__name__}: {str(e)}"}


# ============================================
# 文档解析：MinerU 优先 + docling 回退
# ============================================

# parse_document 可直接读取的纯文本扩展名（无需上传到服务器）
_PARSE_DOCUMENT_TEXT_EXTS = {
    '.txt', '.md', '.py', '.js', '.json', '.yaml', '.yml', '.toml',
    '.html', '.htm', '.css', '.xml', '.csv', '.tsv', '.log', '.ini', '.cfg',
    '.sh', '.bat', '.ps1', '.sql', '.java', '.c', '.cpp', '.h',
    '.go', '.rs', '.rb', '.php', '.vue', '.jsx', '.tsx', '.ts',
    '.r', '.lua', '.pl', '.swift', '.kt', '.scala', '.dart',
    '.conf', '.properties', '.gitignore', '.dockerignore', '.env',
}

# 从服务器 config.py 读取路径配置（混合工具架构：服务器端 GPU 解析）
_MINERU_PATH = Path(getattr(_server_cfg, "MINERU_SOURCE_DIR", str(_PROJECT_ROOT / "MinerU-master")))
_DOCLING_PATH = Path(getattr(_server_cfg, "DOCLING_SOURCE_DIR", str(_PROJECT_ROOT / "docling-main")))

# 文档解析隔离虚拟环境路径（避免主进程被 docling/MinerU 重型依赖污染）
_DOC_PARSER_VENV_DIR = Path(getattr(_server_cfg, "DOC_PARSER_VENV_DIR", str(_PROJECT_ROOT / ".doc_parser_venv")))
_DOC_PARSER_PYTHON = (
    _DOC_PARSER_VENV_DIR / "Scripts" / "python.exe"
    if sys.platform == "win32"
    else _DOC_PARSER_VENV_DIR / "bin" / "python"
)
_DOCUMENT_PARSER_SCRIPT = Path(__file__).resolve().parent / "document_parser.py"

# 解析超时（秒），从 config 读取
PARSE_TIMEOUT = int(getattr(_server_cfg, "DOC_PARSER_TIMEOUT", 300))


def _get_doc_parser_python() -> Optional[Path]:
    """返回文档解析虚拟环境中的 Python 解释器路径（若已创建且存在）。"""
    if _DOC_PARSER_PYTHON.exists():
        return _DOC_PARSER_PYTHON
    return None


def _parse_document_external(file_path: Path, backend: str = "auto") -> Optional[Dict[str, Any]]:
    """在隔离的虚拟环境中调用 document_parser.py 解析文档。

    返回解析结果字典；若外部解释器不可用，返回 None 让上层 fallback 到本进程解析器。
    """
    python_exe = _get_doc_parser_python()
    if python_exe is None:
        logger.info("[parse_document_external] 文档解析虚拟环境不存在，将使用本进程 fallback")
        return None
    if not _DOCUMENT_PARSER_SCRIPT.exists():
        logger.warning(f"[parse_document_external] 外部解析脚本不存在: {_DOCUMENT_PARSER_SCRIPT}")
        return None

    # Windows 下隐藏子进程控制台窗口
    startupinfo = None
    creationflags = 0
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        creationflags = subprocess.CREATE_NO_WINDOW

    cmd = [
        str(python_exe),
        str(_DOCUMENT_PARSER_SCRIPT),
        "--file_path", str(file_path),
        "--backend", backend,
    ]
    logger.info(
        f"[parse_document_external] 调用外部解析器: backend={backend}, "
        f"venv={_DOC_PARSER_VENV_DIR.name}, file={file_path.name}"
    )

    # 为 HuggingFace 镜像站设置环境变量，缓解部分地区访问 Hub 的 SSL/网络问题
    env = os.environ.copy()
    if "HF_ENDPOINT" not in env:
        env["HF_ENDPOINT"] = getattr(_server_cfg, "HF_ENDPOINT", "https://hf-mirror.com")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=PARSE_TIMEOUT,
            encoding="utf-8",
            errors="replace",
            startupinfo=startupinfo,
            creationflags=creationflags,
            env=env,
        )
    except subprocess.TimeoutExpired:
        logger.error(f"[parse_document_external] 外部解析器超时（{PARSE_TIMEOUT}秒）")
        return {
            "success": False,
            "backend": "external",
            "error": f"外部解析器超时（{PARSE_TIMEOUT}秒）",
        }
    except Exception as e:
        logger.error(
            f"[parse_document_external] 启动外部解析器失败: {type(e).__name__}: {e}",
            exc_info=True,
        )
        return None

    stdout = result.stdout or ""
    stderr = result.stderr or ""

    # 有些库会打印进度/日志到 stdout，需要从后往前查找最后一行合法 JSON
    parsed: Optional[Dict[str, Any]] = None
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            candidate = json.loads(line)
            if isinstance(candidate, dict):
                parsed = candidate
                break
        except json.JSONDecodeError:
            continue

    if parsed is None:
        logger.error(
            f"[parse_document_external] 无法从 stdout 解析 JSON, returncode={result.returncode}, "
            f"stdout={stdout[:500]!r}, stderr={stderr[:500]!r}"
        )
        return {
            "success": False,
            "backend": "external",
            "error": "外部解析器输出无法解析为 JSON",
            "stdout_preview": stdout[:1000],
            "stderr_preview": stderr[:1000],
            "returncode": result.returncode,
        }

    if parsed.get("success"):
        logger.info(
            f"[parse_document_external] 解析成功: backend={parsed.get('backend')}, "
            f"chars={parsed.get('char_count')}"
        )
    else:
        logger.warning(f"[parse_document_external] 解析未成功: {parsed.get('error')}")

    return parsed


def _parse_with_mineru(file_path: Path) -> Dict[str, Any]:
    """使用 MinerU CLI 解析文档"""
    # Windows 下隐藏 MinerU 子进程控制台窗口
    startupinfo = None
    creationflags = 0
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        creationflags = subprocess.CREATE_NO_WINDOW

    try:
        # 创建临时输出目录
        out_dir = tempfile.mkdtemp(prefix="mineru_out_")
        cmd = [
            sys.executable, "-m", "mineru.cli.client",
            "-p", str(file_path),
            "-o", out_dir,
        ]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=PARSE_TIMEOUT,
            cwd=str(_MINERU_PATH),
            encoding='utf-8',
            errors='replace',
            startupinfo=startupinfo,
            creationflags=creationflags,
        )
        if result.returncode != 0:
            return {
                "success": False,
                "backend": "mineru",
                "error": result.stderr[:2000] if result.stderr else "未知错误",
                "stdout": result.stdout[:1000] if result.stdout else "",
            }

        # 查找输出文件（MinerU 输出 markdown 文件在 output_dir 下）
        md_files = list(Path(out_dir).rglob("*.md"))
        if not md_files:
            return {
                "success": False,
                "backend": "mineru",
                "error": "MinerU 解析完成但未找到 Markdown 输出文件",
                "output_dir": out_dir,
            }

        # 读取所有 markdown 文件内容并合并
        contents = []
        for md_file in sorted(md_files):
            try:
                contents.append(md_file.read_text(encoding='utf-8'))
            except Exception:
                try:
                    contents.append(md_file.read_text(encoding='gbk'))
                except Exception:
                    pass

        full_content = '\n\n---\n\n'.join(contents)
        # 清理临时目录
        shutil.rmtree(out_dir, ignore_errors=True)

        return {
            "success": True,
            "backend": "mineru",
            "content": full_content,
            "char_count": len(full_content),
            "md_files": len(md_files),
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "backend": "mineru",
            "error": f"MinerU 解析超时（{PARSE_TIMEOUT}秒）",
        }
    except FileNotFoundError:
        return {
            "success": False,
            "backend": "mineru",
            "error": "MinerU 未安装或不可用",
        }
    except Exception as e:
        return {
            "success": False,
            "backend": "mineru",
            "error": f"{type(e).__name__}: {str(e)}",
        }


def _parse_with_docling(file_path: Path) -> Dict[str, Any]:
    """使用 docling Python API 解析文档"""
    try:
        # 尝试导入 docling
        sys.path.insert(0, str(_DOCLING_PATH))
        from docling.document_converter import DocumentConverter

        converter = DocumentConverter()
        result = converter.convert(str(file_path))
        md_content = result.document.export_to_markdown()

        return {
            "success": True,
            "backend": "docling",
            "content": md_content,
            "char_count": len(md_content),
        }
    except ImportError:
        return {
            "success": False,
            "backend": "docling",
            "error": "docling 未安装或不可用",
        }
    except Exception as e:
        return {
            "success": False,
            "backend": "docling",
            "error": f"{type(e).__name__}: {str(e)}",
        }
    finally:
        # 清理 sys.path
        try:
            sys.path.remove(str(_DOCLING_PATH))
        except ValueError:
            pass


def _parse_docx_with_python_docx(file_path: Path) -> Dict[str, Any]:
    """使用 python-docx 直接读取 DOCX 文本（轻量级 fallback）。"""
    try:
        from docx import Document

        doc = Document(str(file_path))
        paragraphs = [p.text for p in doc.paragraphs]
        # 同时读取表格中的文本
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text for cell in row.cells]
                paragraphs.append(" | ".join(row_text))

        content = "\n\n".join(p for p in paragraphs if p.strip())
        return {
            "success": True,
            "backend": "python-docx",
            "content": content,
            "char_count": len(content),
        }
    except ImportError:
        return {
            "success": False,
            "backend": "python-docx",
            "error": "python-docx 未安装",
        }
    except Exception as e:
        return {
            "success": False,
            "backend": "python-docx",
            "error": f"{type(e).__name__}: {str(e)}",
        }


def _parse_pdf_with_pypdfium2(file_path: Path) -> Dict[str, Any]:
    """使用 pypdfium2 直接提取 PDF 文本（轻量级 fallback，无需 GPU/模型）。"""
    logger.info(f"[_parse_pdf_with_pypdfium2] 启动 pypdfium2 解析: {file_path.name}")
    try:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(str(file_path))
        text_parts = []
        for i in range(len(pdf)):
            try:
                page = pdf[i]
                textpage = page.get_textpage()
                text = textpage.get_text_range()
                text_parts.append(text)
            except Exception as page_e:
                logger.warning(f"[_parse_pdf_with_pypdfium2] 页 {i} 解析失败: {page_e}")
                continue
        try:
            pdf.close()
        except Exception:
            pass

        content = "\n\n".join(text_parts)
        if not content.strip():
            return {
                "success": False,
                "backend": "pypdfium2",
                "error": "pypdfium2 未提取到有效文本（PDF 可能是扫描件）",
            }
        logger.info(f"[_parse_pdf_with_pypdfium2] pypdfium2 解析成功: chars={len(content)}, pages={len(text_parts)}")
        return {
            "success": True,
            "backend": "pypdfium2",
            "content": content,
            "char_count": len(content),
            "pages": len(text_parts),
        }
    except ImportError:
        return {
            "success": False,
            "backend": "pypdfium2",
            "error": "pypdfium2 未安装",
        }
    except Exception as e:
        logger.error(f"[_parse_pdf_with_pypdfium2] pypdfium2 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "pypdfium2",
            "error": f"{type(e).__name__}: {str(e)}",
        }


def _parse_pdf_with_pdfplumber(file_path: Path) -> Dict[str, Any]:
    """使用 pdfplumber 提取 PDF 文本（备用 fallback，对表格支持更好）。"""
    logger.info(f"[_parse_pdf_with_pdfplumber] 启动 pdfplumber 解析: {file_path.name}")
    try:
        import pdfplumber

        text_parts = []
        table_count = 0
        with pdfplumber.open(str(file_path)) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                text_parts.append(t)
                try:
                    tables = page.extract_tables() or []
                    for table in tables:
                        table_count += 1
                        for row in table:
                            row_text = " | ".join((cell or "") for cell in row)
                            text_parts.append(row_text)
                except Exception:
                    pass

        content = "\n\n".join(p for p in text_parts if p and p.strip())
        if not content.strip():
            return {
                "success": False,
                "backend": "pdfplumber",
                "error": "pdfplumber 未提取到有效文本",
            }
        logger.info(f"[_parse_pdf_with_pdfplumber] pdfplumber 解析成功: chars={len(content)}, tables={table_count}")
        return {
            "success": True,
            "backend": "pdfplumber",
            "content": content,
            "char_count": len(content),
            "tables": table_count,
        }
    except ImportError:
        return {
            "success": False,
            "backend": "pdfplumber",
            "error": "pdfplumber 未安装",
        }
    except Exception as e:
        logger.error(f"[_parse_pdf_with_pdfplumber] pdfplumber 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "pdfplumber",
            "error": f"{type(e).__name__}: {str(e)}",
        }


def _parse_text_file(file_path: Path) -> Dict[str, Any]:
    """直接读取纯文本文件，返回与文档解析器统一的格式。"""
    logger.info(f"[_parse_text_file] 直接读取文本文件: {file_path.name}")
    try:
        result = _read_file(str(file_path))
        if result.get("error"):
            return {
                "success": False,
                "backend": "read_file",
                "error": result["error"],
            }
        content = result.get("content", "")
        logger.info(
            f"[_parse_text_file] 文本读取成功: chars={len(content)}, lines={result.get('lines', 0)}"
        )
        return {
            "success": True,
            "backend": "read_file",
            "content": content,
            "char_count": len(content),
            "lines": result.get("lines", 0),
        }
    except Exception as e:
        logger.error(f"[_parse_text_file] 文本读取异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "read_file",
            "error": f"{type(e).__name__}: {str(e)}",
        }


def _parse_document(file_path: str = "", backend: str = "auto") -> Dict[str, Any]:
    """解析文档：优先使用隔离虚拟环境，失败后用本进程解析器回退。"""
    logger.info(f"[parse_document] 开始解析: file_path={file_path!r}, backend={backend}")
    try:
        p = _safe_path(file_path)
        resolved_str = str(p)

        if not p.exists():
            parent_hint = f"（父目录存在）" if p.parent.exists() else f"（父目录 {p.parent} 也不存在）"
            logger.warning(f"[parse_document] 文件不存在: {resolved_str}")
            return {
                "error": f"文件不存在: {resolved_str} {parent_hint}",
                "original_path": file_path,
            }
        if p.is_dir():
            logger.warning(f"[parse_document] 路径是目录: {resolved_str}")
            return {
                "error": f"路径是目录，不是文件: {resolved_str}",
                "original_path": file_path,
                "hint": "请传入具体的文件路径（如 .pdf/.docx），而非目录",
            }

        # 支持的文档格式（包含可直接读取的纯文本）
        supported_exts = {
            '.pdf', '.docx', '.doc', '.pptx', '.ppt', '.xlsx', '.xls', '.html', '.htm'
        } | _PARSE_DOCUMENT_TEXT_EXTS
        ext_lower = p.suffix.lower()
        if ext_lower not in supported_exts:
            logger.warning(f"[parse_document] 不支持的文件格式: {p.suffix}")
            return {
                "error": f"不支持的文件格式: {p.suffix}（支持: {', '.join(sorted(supported_exts))}）",
                "file_path": resolved_str,
            }

        # 1) 纯文本文件直接本地读取，避免无意义地上传到服务器
        if ext_lower in _PARSE_DOCUMENT_TEXT_EXTS:
            logger.info(f"[parse_document] 文本文件直接读取: file={p.name}")
            text_result = _parse_text_file(p)
            if text_result.get("success"):
                return text_result
            logger.warning(f"[parse_document] 文本读取失败: {text_result.get('error')}")

        # 2) 优先尝试隔离虚拟环境
        external_result = _parse_document_external(p, backend)
        if external_result is not None and external_result.get("success"):
            logger.info(f"[parse_document] 外部解析器成功: file={p.name}")
            return external_result
        if external_result is not None:
            logger.info("[parse_document] 外部解析器未成功，将使用本进程 fallback")

        # 2) 本进程 fallback
        results = []
        if backend in ("auto", "mineru"):
            logger.info("[parse_document] 尝试本进程 MinerU")
            results.append(("mineru", _parse_with_mineru(p)))
            if results[-1][1].get("success"):
                logger.info("[parse_document] MinerU 解析成功")
                return results[-1][1]

        if backend in ("auto", "docling") or (backend == "mineru" and results and not results[-1][1].get("success")):
            logger.info("[parse_document] 尝试本进程 docling")
            results.append(("docling", _parse_with_docling(p)))
            if results[-1][1].get("success"):
                logger.info("[parse_document] docling 解析成功")
                return results[-1][1]

        # 3) 轻量级 fallback：DOCX 用 python-docx 直接读取
        if p.suffix.lower() == ".docx":
            logger.info("[parse_document] 尝试 python-docx fallback")
            docx_result = _parse_docx_with_python_docx(p)
            if docx_result.get("success"):
                logger.info("[parse_document] python-docx 解析成功")
                return docx_result
            results.append(("python-docx", docx_result))

        # 4) 轻量级 fallback：PDF 用 pypdfium2 / pdfplumber 直接读取
        if p.suffix.lower() == ".pdf":
            logger.info("[parse_document] 尝试 pypdfium2 fallback")
            pdf_result = _parse_pdf_with_pypdfium2(p)
            results.append(("pypdfium2", pdf_result))
            if pdf_result.get("success"):
                logger.info("[parse_document] pypdfium2 解析成功")
                return pdf_result

            logger.info("[parse_document] 尝试 pdfplumber fallback")
            pdf_result2 = _parse_pdf_with_pdfplumber(p)
            results.append(("pdfplumber", pdf_result2))
            if pdf_result2.get("success"):
                logger.info("[parse_document] pdfplumber 解析成功")
                return pdf_result2

        # 全部失败
        errors = []
        dependency_hints = []
        # 合并外部解析器错误信息
        if external_result is not None and not external_result.get("success"):
            ext_err = external_result.get("error", "未知错误")
            errors.append(f"external: {ext_err}")
            for d in external_result.get("details") or []:
                errors.append(f"external_detail: {d}")

        for name, r in results:
            if not r.get("success"):
                err = r.get('error', '未知错误')
                errors.append(f"{name}: {err}")
                # 根据错误类型给出依赖安装提示
                err_lower = str(err).lower()
                if "modulenotfound" in err_lower or "no module named" in err_lower or "未安装" in err_lower:
                    if name == "mineru":
                        dependency_hints.append(
                            "MinerU 依赖未安装。请在 pet_ai 环境或当前 Python 中执行："
                            "pip install -e legacy/MinerU-master（或参考 MinerU-master/pyproject.toml 安装依赖）"
                        )
                    elif name == "docling":
                        dependency_hints.append(
                            "docling 依赖未安装。请在当前 Python 中执行："
                            "pip install -e legacy/docling-main（或参考 docling-main 文档安装）"
                        )

        logger.error(f"[parse_document] 所有解析器都失败: {errors}")
        result = {
            "success": False,
            "error": "所有解析器都失败",
            "details": errors,
            "file_path": resolved_str,
        }
        if dependency_hints:
            result["dependency_hints"] = list(set(dependency_hints))
        return result
    except Exception as e:
        logger.error(f"[parse_document] 解析文档异常: {type(e).__name__}: {str(e)}", exc_info=True)
        return {"error": f"解析文档失败: {type(e).__name__}: {str(e)}"}


# ============================================
# OfficeCLI 工具：操作 Office 文档（.docx/.xlsx/.pptx）
# ============================================

def _office_cli(command: str = "", workdir: str = "") -> Dict[str, Any]:
    """
    通过 OfficeCLI 预编译版操作 Office 文档。

    OfficeCLI 是一个 AI 友好的 CLI 工具，支持创建、查看、编辑、查询 .docx/.xlsx/.pptx 文档。
    官方 SKILL.md 位于 legacy/OfficeCLI-main/SKILL.md，详细用法请参考该文档。

    参数：
        command: 完整的 officecli 命令参数（不含可执行文件名本身）
                 例如：
                   "create report.docx"
                   "view report.docx outline"
                   "set data.xlsx /Sheet1/A1 --prop value=Name --prop bold=true"
                   "add slides.pptx /slide[1] --type shape --prop text=Hello --prop x=2cm --prop y=5cm"
                   "help docx paragraph"
                 注意：路径中含 [N] 索引时 shell 会展开，但本工具直接传给 officecli，
                       不经过 shell，因此无需额外引号。
        workdir: 工作目录（可选，默认为项目根目录）。officecli 会在该目录下解析相对文件路径。

    返回：
        {
            "success": bool,
            "returncode": int,
            "stdout": str,        # 截断至 64KB
            "stderr": str,        # 截断至 8KB
            "command": str,       # 实际执行的命令（含可执行文件路径，便于排查）
            "workdir": str,
            "duration_ms": float,
            "truncated": bool,    # 输出是否被截断
        }
    """
    import time

    # 参数校验
    if not command or not command.strip():
        return {"error": "command 参数不能为空"}

    # 检查 OfficeCLI 可执行文件
    if not _OFFICECLI_PATH.exists():
        logger.error(f"[office_cli] 可执行文件不存在: {_OFFICECLI_PATH}")
        return {
            "error": f"OfficeCLI 可执行文件不存在: {_OFFICECLI_PATH}",
            "hint": "请确认 legacy/OfficeCLI-main/officecli-win-x64.exe 已下载",
        }

    # 解析工作目录
    if workdir:
        wd_path = Path(workdir).expanduser()
        if not wd_path.is_absolute():
            wd_path = _PROJECT_ROOT / wd_path
        wd_path = wd_path.resolve()
        if not wd_path.exists():
            logger.warning(f"[office_cli] 工作目录不存在: {wd_path}")
            return {"error": f"工作目录不存在: {wd_path}"}
    else:
        wd_path = _PROJECT_ROOT

    # 用 shlex.split 解析命令字符串为参数列表
    # Windows 路径使用反斜杠，posix=True 会把反斜杠当转义字符吃掉，
    # 导致 'C:\Users\...' 变成 'C:Users...'。因此在 Windows 上使用 posix=False，
    # 让 shlex 按 Windows/近似 shell 的规则解析引号，保留反斜杠。
    # 非 Windows 平台使用 posix=True，保持标准 shell 行为。
    try:
        args_list = shlex.split(command, posix=sys.platform != "win32")
    except ValueError as e:
        logger.error(f"[office_cli] 命令解析失败: {type(e).__name__}: {e}, command={command!r}")
        return {"error": f"命令解析失败（引号不匹配?）: {type(e).__name__}: {e}"}

    if not args_list:
        return {"error": "命令解析后为空"}

    # shlex.split(posix=False) 会保留参数首尾引号，但 officecli 把引号当值的一部分，
    # 导致 'create "file.docx"' 被识别为 .docx" 扩展名。因此需要去掉每个参数的
    # 外层成对引号（"..." 或 '...'），同时保留引号内部的空格和特殊字符。
    def _strip_outer_quotes(arg: str) -> str:
        arg = arg.strip()
        if len(arg) >= 2 and arg[0] == arg[-1] and arg[0] in ('"', "'"):
            return arg[1:-1]
        return arg

    args_list = [_strip_outer_quotes(a) for a in args_list]

    # 安全检查：禁止 & | > < 等 shell 元字符（已被 shlex 处理，双保险）
    # shlex.split 已经把 command 拆解为参数列表，不会出现 shell 注入

    # 构建完整命令
    full_cmd = [_OFFICECLI_PATH] + args_list

    # 日志（截断长命令）
    log_cmd_preview = command[:200] + ("..." if len(command) > 200 else "")
    logger.info(f"[office_cli] 调用: workdir={wd_path}, cmd={log_cmd_preview!r}")
    logger.debug(f"[office_cli] 完整参数列表: {args_list}")

    # Windows 下隐藏子进程控制台窗口
    startupinfo = None
    creationflags = 0
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        creationflags = subprocess.CREATE_NO_WINDOW

    call_start = time.time()
    try:
        proc = subprocess.run(
            full_cmd,
            cwd=str(wd_path),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=_OFFICECLI_TIMEOUT,
            startupinfo=startupinfo,
            creationflags=creationflags,
        )
    except subprocess.TimeoutExpired:
        duration_ms = round((time.time() - call_start) * 1000.0, 1)
        logger.error(f"[office_cli] 超时 (timeout={_OFFICECLI_TIMEOUT}s), cmd={log_cmd_preview!r}")
        return {
            "success": False,
            "error": f"OfficeCLI 执行超时（{_OFFICECLI_TIMEOUT} 秒）",
            "command": log_cmd_preview,
            "workdir": str(wd_path),
            "duration_ms": duration_ms,
            "timeout": True,
        }
    except FileNotFoundError as e:
        logger.error(f"[office_cli] 可执行文件启动失败: {type(e).__name__}: {e}")
        return {
            "success": False,
            "error": f"OfficeCLI 启动失败: {type(e).__name__}: {e}",
            "command": log_cmd_preview,
        }
    except Exception as e:
        logger.error(f"[office_cli] 执行异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "error": f"OfficeCLI 执行异常: {type(e).__name__}: {e}",
            "command": log_cmd_preview,
        }

    duration_ms = round((time.time() - call_start) * 1000.0, 1)
    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    returncode = proc.returncode

    # 截断输出
    truncated = False
    if len(stdout) > _OFFICECLI_MAX_OUTPUT:
        stdout = stdout[:_OFFICECLI_MAX_OUTPUT] + f"\n... [输出截断，共 {len(proc.stdout or '')} 字符]"
        truncated = True
    if len(stderr) > 8192:
        stderr = stderr[:8192] + f"\n... [stderr 截断，共 {len(proc.stderr or '')} 字符]"

    success = returncode == 0
    if success:
        logger.info(
            f"[office_cli] 成功: returncode=0, duration_ms={duration_ms}, "
            f"stdout_len={len(proc.stdout or '')}, cmd={log_cmd_preview!r}"
        )
    else:
        logger.warning(
            f"[office_cli] 失败: returncode={returncode}, duration_ms={duration_ms}, "
            f"stderr_head={stderr[:200]!r}, cmd={log_cmd_preview!r}"
        )

    return {
        "success": success,
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "command": log_cmd_preview,
        "workdir": str(wd_path),
        "duration_ms": duration_ms,
        "truncated": truncated,
    }


# ============================================
# 工具 Schema（OpenAI function 格式）
# ============================================

TOOL_SCHEMAS: List[Dict] = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取文本文件内容。支持代码、配置文件、Markdown 等文本格式。最大读取 3000 行。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件路径（绝对路径或相对于项目根目录的相对路径），不再限制必须在项目目录内"
                    },
                    "max_lines": {
                        "type": "integer",
                        "description": "最大读取行数（默认 2000，最大 3000）",
                        "default": 2000
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "列出目录内容，返回文件和子目录列表。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "目录路径（默认为项目根目录），不再限制必须在项目目录内",
                        "default": "."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "创建新文件或覆盖已有文件。会自动创建父目录。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件路径，不再限制必须在项目目录内"
                    },
                    "content": {
                        "type": "string",
                        "description": "文件内容"
                    }
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "编辑文件：将文件中的 old_string 替换为 new_string。如果 old_string 出现多次，全部替换。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "文件路径，不再限制必须在项目目录内"
                    },
                    "old_string": {
                        "type": "string",
                        "description": "要替换的原始文本（必须与文件内容完全匹配，包括空格和缩进）"
                    },
                    "new_string": {
                        "type": "string",
                        "description": "替换后的新文本"
                    }
                },
                "required": ["path", "old_string", "new_string"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "删除文件或文件夹。首次调用时不传 confirm 或 confirm=false，会返回确认请求；用户在聊天界面确认后，再次调用并传 confirm=true 执行删除。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "要删除的文件或文件夹路径，不再限制必须在项目目录内"
                    },
                    "confirm": {
                        "type": "boolean",
                        "description": "是否确认删除。首次调用设为 false 或不传，确认后设为 true。",
                        "default": False
                    }
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "parse_document",
            "description": "解析文档（PDF/DOCX/PPTX/XLSX/HTML 等），返回 Markdown 格式内容。优先使用 MinerU，解析失败自动回退到 docling。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "文档文件路径，不再限制必须在项目目录内"
                    },
                    "backend": {
                        "type": "string",
                        "enum": ["auto", "mineru", "docling"],
                        "description": "解析后端：auto（MinerU优先，失败回退docling）/ mineru / docling",
                        "default": "auto"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "office_cli",
            "description": (
                "通过 OfficeCLI 操作 Office 文档（.docx/.xlsx/.pptx）：创建、查看、编辑、查询、批量操作等。"
                "OfficeCLI 是 AI 友好的 CLI，无需安装 Office，支持 L1 读取/L2 DOM 编辑/L3 原始 XML 三层策略。"
                "详细用法请参考 legacy/OfficeCLI-main/SKILL.md（官方 skill 文档）。"
                "常用命令：create / view / get / set / add / remove / move / swap / query / validate / batch / help。"
                "首次使用或不确定属性名时，优先调用 'help <format> <element>' 查询 schema。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": (
                            "完整的 officecli 命令参数（不含可执行文件名本身），例如：\n"
                            "  create report.docx\n"
                            "  view report.docx outline\n"
                            "  get report.docx /body/p[1] --depth 2 --json\n"
                            "  set data.xlsx /Sheet1/A1 --prop value=Name --prop bold=true\n"
                            "  add slides.pptx /slide[1] --type shape --prop text=Hello --prop x=2cm --prop y=5cm\n"
                            "  query report.docx 'paragraph[style=Normal]'\n"
                            "  validate report.docx\n"
                            "  help docx paragraph\n"
                            "  batch data.xlsx --commands '[{\"command\":\"set\",\"path\":\"/Sheet1/A1\",\"props\":{\"value\":\"Done\"}}]'\n"
                            "注意：路径中的 [N] 索引无需额外引号（本工具不经过 shell）"
                        )
                    },
                    "workdir": {
                        "type": "string",
                        "description": "工作目录（可选，默认为项目根目录）。officecli 会在该目录下解析相对文件路径",
                        "default": ""
                    }
                },
                "required": ["command"]
            }
        }
    },
]

# 工具实现映射
TOOL_IMPLEMENTATIONS: Dict[str, Any] = {
    "read_file": lambda args: _read_file(
        path=args.get("path", ""),
        max_lines=args.get("max_lines", 2000),
    ),
    "list_directory": lambda args: _list_directory(
        path=args.get("path", "."),
    ),
    "create_file": lambda args: _create_file(
        path=args.get("path", ""),
        content=args.get("content", ""),
    ),
    "edit_file": lambda args: _edit_file(
        path=args.get("path", ""),
        old_string=args.get("old_string", ""),
        new_string=args.get("new_string", ""),
    ),
    "delete_file": lambda args: _delete_file(
        path=args.get("path", ""),
        confirm=args.get("confirm", False),
    ),
    "parse_document": lambda args: _parse_document(
        file_path=args.get("file_path", ""),
        backend=args.get("backend", "auto"),
    ),
    "office_cli": lambda args: _office_cli(
        command=args.get("command", ""),
        workdir=args.get("workdir", ""),
    ),
}
