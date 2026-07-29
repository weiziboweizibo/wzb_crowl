"""服务器端完整工具端到端测试

测试范围：
  1. 文件操作工具（read/create/edit/delete/list）
  2. 文档解析（DOCX，依赖 docling/MinerU/python-docx）
  3. hybrid 路由（parse_document + ui_tars_infer）
  4. OfficeCLI（仅 Windows 客户端，服务器端跳过）

运行方式：
  cd /root/pet_ai_backend
  source venv/bin/activate
  python tests/test_server_tools_e2e.py
"""
import os
import sys
import io
import json
import tempfile
import zipfile
from pathlib import Path

# 确保能 import backend 模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ============================================
# 结果收集
# ============================================
PASS = "\033[92m✓\033[0m"
FAIL = "\033[91m✗\033[0m"
SKIP = "\033[93m⊘\033[0m"
results = []


def check(name, cond, detail=""):
    status = PASS if cond else FAIL
    results.append((name, cond, detail))
    print(f"{status} {name}: {detail[:150]}")


def skip(name, reason=""):
    results.append((name, None, reason))
    print(f"{SKIP} {name}: {reason[:150]}")


# ============================================
# 1. 文件操作工具测试
# ============================================
print("\n" + "=" * 60)
print("  1. 文件操作工具测试")
print("=" * 60)

from mcp.file_tools import (
    _read_file, _list_directory, _create_file, _edit_file,
    _delete_file, _parse_document_external, _parse_with_mineru,
    _parse_with_docling, _parse_docx_with_python_docx,
    _safe_path, _PROJECT_ROOT,
)

# 1.1 读取文件
r = _read_file(path="config.py", max_lines=10)
check("read config.py", r.get("content") is not None,
      f"lines={r.get('lines')}, error={r.get('error', '')[:60]}")

# 1.2 读取不存在的文件
r = _read_file(path="nonexistent_file.txt")
check("read nonexistent", "error" in r, f"error={r.get('error', '')[:60]}")

# 1.3 读取目录（应报错）
r = _read_file(path="mcp")
check("read directory rejected", "error" in r, f"error={r.get('error', '')[:60]}")

# 1.4 创建文件
r = _create_file(path="tests/_test_server_e2e.py", content="print('hello')")
check("create .py", r.get("action") == "created", f"action={r.get('action')}")

# 1.5 覆盖文件
r = _create_file(path="tests/_test_server_e2e.py", content="print('updated')")
check("overwrite file", r.get("action") == "overwritten", f"action={r.get('action')}")

# 1.6 编辑文件
r = _edit_file(path="tests/_test_server_e2e.py", old_string="print('updated')", new_string="print('edited')")
check("edit file", r.get("replacements") == 1, f"replacements={r.get('replacements')}")

# 1.7 列出目录
r = _list_directory(path=".")
check("list root", r.get("items") is not None and len(r.get("items", [])) > 0,
      f"total={r.get('total')}")

# 1.8 删除文件（需要确认）
r = _delete_file(path="tests/_test_server_e2e.py", confirm=False)
check("delete needs confirm", r.get("needs_confirmation") == True,
      f"needs_confirmation={r.get('needs_confirmation')}")

r = _delete_file(path="tests/_test_server_e2e.py", confirm=True)
check("delete confirmed", r.get("deleted") == True, f"deleted={r.get('deleted')}")


# ============================================
# 2. 文档解析测试
# ============================================
print("\n" + "=" * 60)
print("  2. 文档解析测试")
print("=" * 60)


def _make_sample_docx() -> Path:
    """创建一个最小化的 DOCX 测试文件"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "word/_rels/document.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>',
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Hello Crowl Server Test</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    tmp_path = Path(tempfile.mktemp(suffix=".docx", prefix="test_doc_"))
    tmp_path.write_bytes(buf.getvalue())
    return tmp_path


docx_path = _make_sample_docx()

# 2.1 python-docx 直接解析
r = _parse_docx_with_python_docx(docx_path)
check("parse docx with python-docx",
      r.get("success") is True and "Hello Crowl" in r.get("content", ""),
      f"backend={r.get('backend')}, chars={r.get('char_count')}")

# 2.2 docling 解析（可能未安装，跳过）
try:
    r = _parse_with_docling(docx_path)
    if r.get("success"):
        check("parse docx with docling", True,
              f"chars={r.get('char_count')}")
    else:
        skip("parse docx with docling", f"docling 未就绪: {r.get('error', '')[:80]}")
except Exception as e:
    skip("parse docx with docling", f"异常: {type(e).__name__}: {str(e)[:80]}")

# 2.3 MinerU 解析（可能未安装，跳过）
try:
    r = _parse_with_mineru(docx_path)
    if r.get("success"):
        check("parse docx with MinerU", True,
              f"chars={r.get('char_count')}")
    else:
        skip("parse docx with MinerU", f"MinerU 未就绪: {r.get('error', '')[:80]}")
except Exception as e:
    skip("parse docx with MinerU", f"异常: {type(e).__name__}: {str(e)[:80]}")

# 2.4 外部解析器（隔离 venv）
r = _parse_document_external(docx_path, backend="auto")
if r is None:
    skip("parse_document external", "隔离虚拟环境未创建")
elif r.get("success"):
    check("parse_document external", True,
          f"backend={r.get('backend')}, chars={r.get('char_count')}")
else:
    skip("parse_document external", f"未成功: {r.get('error', '')[:80]}")

# 清理测试文件
try:
    docx_path.unlink(missing_ok=True)
except Exception:
    pass


# ============================================
# 3. hybrid 路由测试（通过 TestClient）
# ============================================
print("\n" + "=" * 60)
print("  3. hybrid 路由测试")
print("=" * 60)


def _make_sample_docx_bytes() -> bytes:
    """创建最小化 DOCX 文件内容（bytes 形式，用于 HTTP 上传）"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "word/_rels/document.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>',
        )
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Hybrid parse document test</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    return buf.getvalue()


try:
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)

    # 3.1 health 检查
    resp = client.get("/health")
    check("GET /health", resp.status_code == 200,
          f"status={resp.status_code}")

    # 3.2 parse_document 空文件
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("empty.docx", io.BytesIO(b""), "application/octet-stream")},
        headers={"X-API-Key": "password"},
    )
    check("parse_document empty file", resp.status_code == 400,
          f"status={resp.status_code}")

    # 3.3 parse_document 不支持的格式
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.txt", io.BytesIO(b"hello"), "text/plain")},
        headers={"X-API-Key": "password"},
    )
    check("parse_document unsupported ext", resp.status_code == 400,
          f"status={resp.status_code}")

    # 3.4 parse_document 缺少 API Key
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.docx", io.BytesIO(b"fake"), "application/octet-stream")},
    )
    check("parse_document no api key", resp.status_code == 401,
          f"status={resp.status_code}")

    # 3.5 ui_tars_infer 缺少 API Key
    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={"instruction": "test"},
    )
    check("ui_tars_infer no api key", resp.status_code == 401,
          f"status={resp.status_code}")

    # 3.6 ui_tars_infer 缺少必填字段
    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={"instruction": "test"},
        headers={"X-API-Key": "password"},
    )
    check("ui_tars_infer validation error", resp.status_code == 422,
          f"status={resp.status_code}")

    # 3.7 parse_document DOCX 实际解析
    docx_bytes = _make_sample_docx_bytes()
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.docx", io.BytesIO(docx_bytes), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"backend": "auto", "max_pages": "10"},
        headers={"X-API-Key": "password"},
    )
    data = resp.json()
    if data.get("success"):
        check("parse_document DOCX success", True,
              f"backend={data.get('backend')}, chars={len(data.get('text', ''))}")
    else:
        skip("parse_document DOCX success",
             f"解析环境未就绪: {data.get('error', '')[:80]}")

except Exception as e:
    check("hybrid 路由测试", False, f"异常: {type(e).__name__}: {str(e)[:120]}")


# ============================================
# 4. 模型管理器状态检查
# ============================================
print("\n" + "=" * 60)
print("  4. 模型管理器状态检查")
print("=" * 60)

try:
    from model_manager import model_manager
    status = model_manager.get_status()
    check("model_manager status", "level" in status or "current" in str(status),
          f"keys={list(status.keys())[:5]}")
except Exception as e:
    check("model_manager status", False, f"异常: {type(e).__name__}: {str(e)[:80]}")


# ============================================
# 汇总
# ============================================
print("\n" + "=" * 60)
print("  汇总")
print("=" * 60)
total = len(results)
passed = sum(1 for _, c, _ in results if c is True)
failed = sum(1 for _, c, _ in results if c is False)
skipped = sum(1 for _, c, _ in results if c is None)
print(f"总计: {total}, 通过: {passed}, 失败: {failed}, 跳过: {skipped}")
if failed:
    print("\n失败项:")
    for name, cond, detail in results:
        if cond is False:
            print(f"  {FAIL} {name}: {detail[:120]}")

sys.exit(1 if failed > 0 else 0)
