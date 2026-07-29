"""文档解析外部入口（服务器端混合工具）

被 file_tools.py 以子进程方式调用，运行在拥有 docling / MinerU 依赖的
Python 解释器中。主进程 Python 环境无需安装这些重型依赖。

服务器端部署：
    - docling / MinerU 通过部署脚本安装到隔离虚拟环境
    - 源码目录由 config.py 的 DOCLING_SOURCE_DIR / MINERU_SOURCE_DIR 指定
    - HuggingFace 镜像由 config.py 的 HF_ENDPOINT 指定

用法：
    python document_parser.py --file_path <path> --backend <auto|mineru|docling>

输出：
    JSON 对象写入 stdout，包含 success/backend/content/char_count/error 等字段。
"""
import argparse
import json
import logging
import os
import shutil
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any, Dict


# 配置统一日志输出（独立子进程使用 stderr，便于主进程收集排查）
logging.basicConfig(
    level=logging.INFO,
    format="[document-parser] %(levelname)s: %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("document_parser")


# 服务器端项目根目录
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# 尝试从 config.py 读取路径配置
try:
    sys.path.insert(0, str(_PROJECT_ROOT / "backend"))
    import config as _server_cfg
    _DOCLING_SOURCE_DIR = Path(getattr(_server_cfg, "DOCLING_SOURCE_DIR", str(_PROJECT_ROOT / "docling-main")))
    _MINERU_SOURCE_DIR = Path(getattr(_server_cfg, "MINERU_SOURCE_DIR", str(_PROJECT_ROOT / "MinerU-master")))
    _HF_ENDPOINT = getattr(_server_cfg, "HF_ENDPOINT", "https://hf-mirror.com")
except ImportError:
    _DOCLING_SOURCE_DIR = _PROJECT_ROOT / "docling-main"
    _MINERU_SOURCE_DIR = _PROJECT_ROOT / "MinerU-master"
    _HF_ENDPOINT = "https://hf-mirror.com"

# 设置 HuggingFace 镜像
if "HF_ENDPOINT" not in os.environ:
    os.environ["HF_ENDPOINT"] = _HF_ENDPOINT

# 把本地源码路径加入 sys.path，允许在未 editable-install 时直接运行
if _DOCLING_SOURCE_DIR.exists():
    sys.path.insert(0, str(_DOCLING_SOURCE_DIR))
if _MINERU_SOURCE_DIR.exists():
    sys.path.insert(0, str(_MINERU_SOURCE_DIR))


def _parse_with_mineru(file_path: Path) -> Dict[str, Any]:
    """使用 MinerU CLI 解析文档"""
    import subprocess

    logger.info(f"[_parse_with_mineru] 启动 MinerU 解析: {file_path.name}")
    out_dir = tempfile.mkdtemp(prefix="mineru_out_")
    try:
        cmd = [
            sys.executable, "-m", "mineru.cli.client",
            "-p", str(file_path),
            "-o", out_dir,
        ]
        # 若 MinerU 源码目录存在，则在该目录下执行（兼容 editable install 场景）
        cwd = str(_MINERU_SOURCE_DIR) if _MINERU_SOURCE_DIR.exists() else None
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            cwd=cwd,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            err = result.stderr[:2000] if result.stderr else "未知错误"
            logger.error(f"[_parse_with_mineru] MinerU 返回非零: {err[:200]!r}")
            return {
                "success": False,
                "backend": "mineru",
                "error": err,
                "stdout": result.stdout[:1000] if result.stdout else "",
            }

        md_files = list(Path(out_dir).rglob("*.md"))
        if not md_files:
            logger.warning(f"[_parse_with_mineru] MinerU 解析完成但未找到 Markdown 输出文件")
            return {
                "success": False,
                "backend": "mineru",
                "error": "MinerU 解析完成但未找到 Markdown 输出文件",
                "output_dir": out_dir,
            }

        contents = []
        for md_file in sorted(md_files):
            try:
                contents.append(md_file.read_text(encoding="utf-8"))
            except Exception:
                try:
                    contents.append(md_file.read_text(encoding="gbk"))
                except Exception:
                    pass

        full_content = "\n\n---\n\n".join(contents)
        logger.info(f"[_parse_with_mineru] MinerU 解析成功: chars={len(full_content)}, md_files={len(md_files)}")
        return {
            "success": True,
            "backend": "mineru",
            "content": full_content,
            "char_count": len(full_content),
            "md_files": len(md_files),
        }
    except Exception as e:
        logger.error(f"[_parse_with_mineru] MinerU 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "mineru",
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
        }
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


def _parse_with_docling(file_path: Path) -> Dict[str, Any]:
    """使用 docling Python API 解析文档"""
    logger.info(f"[_parse_with_docling] 启动 docling 解析: {file_path.name}")
    try:
        from docling.document_converter import DocumentConverter

        converter = DocumentConverter()
        result = converter.convert(str(file_path))
        md_content = result.document.export_to_markdown()

        logger.info(f"[_parse_with_docling] docling 解析成功: chars={len(md_content)}")
        return {
            "success": True,
            "backend": "docling",
            "content": md_content,
            "char_count": len(md_content),
        }
    except Exception as e:
        logger.error(f"[_parse_with_docling] docling 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "docling",
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
        }


def _parse_docx_with_python_docx(file_path: Path) -> Dict[str, Any]:
    """使用 python-docx 直接读取 DOCX 文本（轻量级 fallback）"""
    logger.info(f"[_parse_docx_with_python_docx] 启动 python-docx 解析: {file_path.name}")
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
        if not content:
            return {
                "success": False,
                "backend": "python-docx",
                "error": "python-docx 未提取到有效文本",
            }
        logger.info(f"[_parse_docx_with_python_docx] python-docx 解析成功: chars={len(content)}")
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
        logger.error(f"[_parse_docx_with_python_docx] python-docx 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "python-docx",
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
        }


def _parse_pdf_with_pypdfium2(file_path: Path) -> Dict[str, Any]:
    """使用 pypdfium2 直接提取 PDF 文本（轻量级 fallback，无需 GPU/模型）"""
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
        # 显式关闭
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
            "traceback": traceback.format_exc(),
        }


def _parse_pdf_with_pdfplumber(file_path: Path) -> Dict[str, Any]:
    """使用 pdfplumber 提取 PDF 文本（备用 fallback，对表格支持更好）"""
    logger.info(f"[_parse_pdf_with_pdfplumber] 启动 pdfplumber 解析: {file_path.name}")
    try:
        import pdfplumber

        text_parts = []
        table_count = 0
        with pdfplumber.open(str(file_path)) as pdf:
            for page in pdf.pages:
                # 提取文本
                t = page.extract_text() or ""
                text_parts.append(t)
                # 提取表格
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
            "traceback": traceback.format_exc(),
        }


def _parse_pptx_with_python_pptx(file_path: Path) -> Dict[str, Any]:
    """使用 python-pptx 直接读取 PPTX 文本（轻量级 fallback）"""
    logger.info(f"[_parse_pptx_with_python_pptx] 启动 python-pptx 解析: {file_path.name}")
    try:
        from pptx import Presentation

        prs = Presentation(str(file_path))
        text_parts = []
        for slide_idx, slide in enumerate(prs.slides, start=1):
            slide_texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        text = para.text
                        if text and text.strip():
                            slide_texts.append(text)
                # 表格
                if shape.has_table:
                    table = shape.table
                    for row in table.rows:
                        row_text = " | ".join(cell.text for cell in row.cells)
                        slide_texts.append(row_text)
            if slide_texts:
                text_parts.append(f"## Slide {slide_idx}\n\n" + "\n\n".join(slide_texts))

        content = "\n\n---\n\n".join(text_parts)
        if not content.strip():
            return {
                "success": False,
                "backend": "python-pptx",
                "error": "python-pptx 未提取到有效文本",
            }
        logger.info(f"[_parse_pptx_with_python_pptx] python-pptx 解析成功: chars={len(content)}, slides={len(text_parts)}")
        return {
            "success": True,
            "backend": "python-pptx",
            "content": content,
            "char_count": len(content),
            "slides": len(text_parts),
        }
    except ImportError:
        return {
            "success": False,
            "backend": "python-pptx",
            "error": "python-pptx 未安装",
        }
    except Exception as e:
        logger.error(f"[_parse_pptx_with_python_pptx] python-pptx 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "python-pptx",
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
        }


def _parse_xlsx_with_openpyxl(file_path: Path) -> Dict[str, Any]:
    """使用 openpyxl 直接读取 XLSX 文本（轻量级 fallback）"""
    logger.info(f"[_parse_xlsx_with_openpyxl] 启动 openpyxl 解析: {file_path.name}")
    try:
        from openpyxl import load_workbook

        wb = load_workbook(str(file_path), read_only=True, data_only=True)
        text_parts = []
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            rows_text = []
            for row in ws.iter_rows(values_only=True):
                row_text = " | ".join(str(c) if c is not None else "" for c in row)
                if row_text.strip(" |"):
                    rows_text.append(row_text)
            if rows_text:
                text_parts.append(f"## Sheet: {sheet_name}\n\n" + "\n".join(rows_text))
        wb.close()

        content = "\n\n---\n\n".join(text_parts)
        if not content.strip():
            return {
                "success": False,
                "backend": "openpyxl",
                "error": "openpyxl 未提取到有效文本",
            }
        logger.info(f"[_parse_xlsx_with_openpyxl] openpyxl 解析成功: chars={len(content)}, sheets={len(text_parts)}")
        return {
            "success": True,
            "backend": "openpyxl",
            "content": content,
            "char_count": len(content),
            "sheets": len(text_parts),
        }
    except ImportError:
        return {
            "success": False,
            "backend": "openpyxl",
            "error": "openpyxl 未安装",
        }
    except Exception as e:
        logger.error(f"[_parse_xlsx_with_openpyxl] openpyxl 解析异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "success": False,
            "backend": "openpyxl",
            "error": f"{type(e).__name__}: {str(e)}",
            "traceback": traceback.format_exc(),
        }


def main():
    parser = argparse.ArgumentParser(description="文档解析外部入口")
    parser.add_argument("--file_path", required=True, help="要解析的文档路径")
    parser.add_argument(
        "--backend",
        choices=["auto", "mineru", "docling"],
        default="auto",
        help="解析后端",
    )
    args = parser.parse_args()

    logger.info(f"[main] 启动文档解析: file_path={args.file_path!r}, backend={args.backend}")

    file_path = Path(args.file_path).resolve()
    if not file_path.exists():
        logger.error(f"[main] 文件不存在: {file_path}")
        print(json.dumps({"success": False, "error": f"文件不存在: {file_path}"}, ensure_ascii=False))
        return 1
    if file_path.is_dir():
        logger.error(f"[main] 路径是目录: {file_path}")
        print(json.dumps({"success": False, "error": f"路径是目录: {file_path}"}, ensure_ascii=False))
        return 1

    supported_exts = {".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".html", ".htm"}
    if file_path.suffix.lower() not in supported_exts:
        logger.error(f"[main] 不支持的格式: {file_path.suffix}")
        print(json.dumps({
            "success": False,
            "error": f"不支持的格式: {file_path.suffix}（支持: {', '.join(sorted(supported_exts))}）",
        }, ensure_ascii=False))
        return 1

    results = []
    if args.backend in ("auto", "mineru"):
        results.append(("mineru", _parse_with_mineru(file_path)))
        if results[-1][1].get("success"):
            logger.info("[main] MinerU 解析成功，返回结果")
            print(json.dumps(results[-1][1], ensure_ascii=False))
            return 0

    if args.backend in ("auto", "docling") or (
        args.backend == "mineru" and results and not results[-1][1].get("success")
    ):
        results.append(("docling", _parse_with_docling(file_path)))
        if results[-1][1].get("success"):
            logger.info("[main] docling 解析成功，返回结果")
            print(json.dumps(results[-1][1], ensure_ascii=False))
            return 0

    # 轻量级 fallback（按文件类型选择对应的轻量级解析器）
    suffix = file_path.suffix.lower()
    fallback_result = None

    if suffix == ".docx":
        fallback_result = _parse_docx_with_python_docx(file_path)
        results.append(("python-docx", fallback_result))
    elif suffix == ".pdf":
        # PDF 优先用 pypdfium2，失败再用 pdfplumber
        fallback_result = _parse_pdf_with_pypdfium2(file_path)
        results.append(("pypdfium2", fallback_result))
        if not fallback_result.get("success"):
            fallback_result2 = _parse_pdf_with_pdfplumber(file_path)
            results.append(("pdfplumber", fallback_result2))
            if fallback_result2.get("success"):
                fallback_result = fallback_result2
    elif suffix == ".pptx":
        fallback_result = _parse_pptx_with_python_pptx(file_path)
        results.append(("python-pptx", fallback_result))
    elif suffix == ".xlsx":
        fallback_result = _parse_xlsx_with_openpyxl(file_path)
        results.append(("openpyxl", fallback_result))

    if fallback_result and fallback_result.get("success"):
        logger.info(f"[main] 轻量级 fallback 解析成功: backend={fallback_result.get('backend')}")
        print(json.dumps(fallback_result, ensure_ascii=False))
        return 0

    errors = [f"{name}: {r.get('error', '未知错误')}" for name, r in results]
    logger.error(f"[main] 所有解析器都失败: {errors}")
    print(json.dumps({
        "success": False,
        "error": "所有解析器都失败",
        "details": errors,
        "file_path": str(file_path),
    }, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())
