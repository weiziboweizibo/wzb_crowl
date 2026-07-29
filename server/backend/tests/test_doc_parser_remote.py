"""服务器端文档解析功能测试脚本

在服务器上以 .doc_parser_venv 环境运行，验证：
1. python-docx 直接解析 DOCX
2. document_parser.py 入口脚本（auto/mineru/docling 三级 fallback）
3. PDF 解析（如可用）

用法：
    source /root/pet_ai_backend/.doc_parser_venv/bin/activate
    python test_doc_parser_remote.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# 把 mcp 目录加入 path 以便直接 import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))


def _ok(name: str, cond: bool, detail: str = "") -> bool:
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name}" + (f" - {detail}" if detail else ""))
    return bool(cond)


def make_sample_docx(path: Path):
    """创建一个简单的 DOCX 测试文件"""
    from docx import Document
    doc = Document()
    doc.add_heading("Crowl 测试文档", level=1)
    doc.add_paragraph("这是一个用于测试文档解析功能的DOCX文件。")
    doc.add_paragraph("包含中文、English mixed content 和数字 12345。")
    # 添加表格
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "姓名"
    table.cell(0, 1).text = "年龄"
    table.cell(1, 0).text = "Alice"
    table.cell(1, 1).text = "20"
    doc.save(str(path))


def make_sample_pdf(path: Path):
    """创建一个简单的 PDF 测试文件（用 reportlab）"""
    try:
        from reportlab.pdfgen import canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        # 尝试注册一个中文字体
        c = canvas.Canvas(str(path))
        c.drawString(100, 750, "Crowl PDF Test Document")
        c.drawString(100, 730, "Hello, this is a test PDF for document parsing.")
        c.drawString(100, 710, "Numbers: 12345, 67890")
        c.save()
        return True
    except Exception as e:
        print(f"[SKIP] 无法创建 PDF 测试文件: {e}")
        return False


def test_python_docx_direct():
    """测试 1: 直接用 python-docx 解析"""
    print("\n===== Test 1: python-docx 直接解析 =====")
    with tempfile.TemporaryDirectory() as tmp:
        docx_path = Path(tmp) / "test.docx"
        make_sample_docx(docx_path)

        # 直接调用 _parse_docx_with_python_docx
        try:
            from document_parser import _parse_docx_with_python_docx
            result = _parse_docx_with_python_docx(docx_path)
            ok1 = _ok(
                "python-docx 返回成功",
                result.get("success") is True,
                f"backend={result.get('backend')}, chars={result.get('char_count')}",
            )
            ok2 = _ok(
                "python-docx 提取到中文内容",
                "测试文档" in result.get("content", ""),
                f"content[:80]={result.get('content', '')[:80]!r}",
            )
            ok3 = _ok(
                "python-docx 提取到表格内容",
                "Alice" in result.get("content", ""),
                "表格内容已提取",
            )
            return ok1 and ok2 and ok3
        except Exception as e:
            _ok("python-docx 直接解析", False, f"{type(e).__name__}: {e}")
            return False


def test_document_parser_script_docx():
    """测试 2: 通过 document_parser.py 脚本解析 DOCX"""
    print("\n===== Test 2: document_parser.py 解析 DOCX =====")
    with tempfile.TemporaryDirectory() as tmp:
        docx_path = Path(tmp) / "test.docx"
        make_sample_docx(docx_path)

        script = Path(__file__).resolve().parent.parent / "mcp" / "document_parser.py"
        # 调用脚本
        result = subprocess.run(
            [sys.executable, str(script), "--file_path", str(docx_path), "--backend", "auto"],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode != 0:
            _ok("document_parser.py 退出码", False, f"returncode={result.returncode}, stderr={result.stderr[:500]}")
            return False

        try:
            data = json.loads(result.stdout.strip().split("\n")[-1])
        except Exception as e:
            _ok("解析 JSON 输出", False, f"{e}, stdout={result.stdout[:500]}")
            return False

        ok1 = _ok(
            "document_parser.py 返回成功",
            data.get("success") is True,
            f"backend={data.get('backend')}, chars={data.get('char_count')}",
        )
        ok2 = _ok(
            "document_parser.py 提取到内容",
            "测试文档" in data.get("content", ""),
            f"content[:80]={data.get('content', '')[:80]!r}",
        )
        return ok1 and ok2


def test_document_parser_script_pdf():
    """测试 3: 通过 document_parser.py 脚本解析 PDF"""
    print("\n===== Test 3: document_parser.py 解析 PDF =====")
    with tempfile.TemporaryDirectory() as tmp:
        pdf_path = Path(tmp) / "test.pdf"
        if not make_sample_pdf(pdf_path):
            print("[SKIP] PDF 测试跳过（无 reportlab）")
            return True

        script = Path(__file__).resolve().parent.parent / "mcp" / "document_parser.py"
        result = subprocess.run(
            [sys.executable, str(script), "--file_path", str(pdf_path), "--backend", "auto"],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode != 0:
            _ok("PDF document_parser.py 退出码", False, f"returncode={result.returncode}, stderr={result.stderr[:500]}")
            return False

        try:
            data = json.loads(result.stdout.strip().split("\n")[-1])
        except Exception as e:
            _ok("PDF 解析 JSON 输出", False, f"{e}, stdout={result.stdout[:500]}")
            return False

        ok1 = _ok(
            "PDF document_parser.py 返回成功",
            data.get("success") is True,
            f"backend={data.get('backend')}, chars={data.get('char_count')}",
        )
        ok2 = _ok(
            "PDF 提取到内容",
            "Crowl" in data.get("content", "") or "test" in data.get("content", "").lower(),
            f"content[:80]={data.get('content', '')[:80]!r}",
        )
        return ok1 and ok2


def test_backends_available():
    """测试 4: 验证关键依赖可用"""
    print("\n===== Test 4: 验证依赖可用性 =====")
    all_ok = True
    for mod_name in ["docx", "torch", "pypdfium2", "pdfplumber"]:
        try:
            __import__(mod_name)
            _ok(f"import {mod_name}", True)
        except ImportError as e:
            _ok(f"import {mod_name}", False, str(e))
            all_ok = False

    # docling 和 mineru 是可选的
    for mod_name in ["docling", "mineru"]:
        try:
            __import__(mod_name)
            _ok(f"import {mod_name} (可选)", True)
        except ImportError as e:
            _ok(f"import {mod_name} (可选)", False, str(e))
    return all_ok


def main():
    print("=" * 60)
    print("  服务器端文档解析功能测试")
    print("=" * 60)
    print(f"Python: {sys.executable}")
    print(f"Version: {sys.version}")

    results = []
    results.append(("依赖可用性", test_backends_available()))
    results.append(("python-docx 直接解析", test_python_docx_direct()))
    results.append(("document_parser.py 解析 DOCX", test_document_parser_script_docx()))
    results.append(("document_parser.py 解析 PDF", test_document_parser_script_pdf()))

    print("\n" + "=" * 60)
    print("  测试汇总")
    print("=" * 60)
    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    for name, ok in results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"\n总计: {passed}/{total} 通过")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
