"""诊断 PDF 解析失败原因"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))

# 创建测试 PDF
from reportlab.pdfgen import canvas

pdf_path = "/tmp/test_diag.pdf"
c = canvas.Canvas(pdf_path)
c.drawString(100, 750, "Crowl PDF Test")
c.drawString(100, 730, "Hello PDF parsing test")
c.drawString(100, 710, "Numbers 12345")
c.save()
print(f"PDF created: {pdf_path}")

# 测试 MinerU
print("\n=== MinerU ===")
from document_parser import _parse_with_mineru
r = _parse_with_mineru(Path(pdf_path))
print(f"success: {r.get('success')}")
print(f"backend: {r.get('backend')}")
err = str(r.get('error', ''))
print(f"error (first 2000 chars): {err[:2000]}")
if 'stdout' in r:
    print(f"stdout (first 1000): {r['stdout'][:1000]}")

# 测试 docling
print("\n=== docling ===")
from document_parser import _parse_with_docling
r = _parse_with_docling(Path(pdf_path))
print(f"success: {r.get('success')}")
print(f"backend: {r.get('backend')}")
err = str(r.get('error', ''))
print(f"error (first 2000 chars): {err[:2000]}")

# 测试 pypdfium2 (轻量级 fallback)
print("\n=== pypdfium2 (fallback) ===")
try:
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    text_parts = []
    for i in range(len(pdf)):
        page = pdf[i]
        textpage = page.get_textpage()
        text = textpage.get_text_range()
        text_parts.append(text)
    full = "\n\n".join(text_parts)
    print(f"success: True")
    print(f"chars: {len(full)}")
    print(f"content[:200]: {full[:200]!r}")
except Exception as e:
    print(f"success: False")
    print(f"error: {type(e).__name__}: {e}")

# 测试 pdfplumber
print("\n=== pdfplumber (fallback) ===")
try:
    import pdfplumber
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            text_parts.append(t)
    full = "\n\n".join(text_parts)
    print(f"success: True")
    print(f"chars: {len(full)}")
    print(f"content[:200]: {full[:200]!r}")
except Exception as e:
    print(f"success: False")
    print(f"error: {type(e).__name__}: {e}")
