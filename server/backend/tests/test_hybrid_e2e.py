"""混合工具端到端测试

测试服务器端 /hybrid 路由：
  - POST /hybrid/parse_document  文档解析（docling/MinerU）
  - POST /hybrid/ui_tars_infer   UI-TARS 视觉推理

运行方式：
  cd server/backend
  python -m pytest tests/test_hybrid_e2e.py -v

说明：
  - 文档解析依赖服务器上已部署的 docling/MinerU 隔离虚拟环境；
    若未部署，相关测试会被跳过并给出提示。
  - UI-TARS 推理依赖 LM Studio 已加载 ui-tars 模型；
    本测试通过 mock model_manager 验证接口链路，不依赖真实模型推理。
"""
import os
import sys
import json
import tempfile
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 确保能 import backend 主模块
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import app


client = TestClient(app)


# ============================================
# 通用错误格式断言
# ============================================
def _assert_error_response(resp, expected_status: int):
    assert resp.status_code == expected_status, (
        f"期望状态码 {expected_status}，实际 {resp.status_code}，body={resp.text[:500]}"
    )
    data = resp.json()
    assert data.get("success") is False
    assert "error" in data
    return data


# ============================================
# 1. parse_document 端点测试
# ============================================
def _make_sample_docx() -> bytes:
    """构造一个最小化的 DOCX 文件（zip 格式，内含 word/document.xml）"""
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # [Content_Types].xml
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        # _rels/.rels
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>",
        )
        # word/_rels/document.xml.rels
        zf.writestr(
            "word/_rels/document.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>',
        )
        # word/document.xml
        zf.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Hello Crowl</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    return buf.getvalue()


def test_parse_document_success_or_skip():
    """上传合法 DOCX，期望解析成功（依赖服务器 docling/MinerU 环境）。

    若后端均不可用，测试跳过而不是失败，避免阻塞 CI。
    """
    docx_bytes = _make_sample_docx()
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.docx", io.BytesIO(docx_bytes), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"backend": "auto", "max_pages": "10"},
        headers={"X-API-Key": "password"},
    )

    data = resp.json()
    if not data.get("success"):
        # 记录详细错误后跳过：通常是因为服务器未部署 docling/MinerU
        pytest.skip(
            f"服务器文档解析环境未就绪: {data.get('error')} | details={data.get('details', [])}"
        )

    assert resp.status_code == 200
    assert data.get("success") is True
    assert data.get("backend") in ("docling", "mineru", "external", "python-docx")
    assert len(data.get("text", "")) > 0
    assert data.get("file_size", 0) > 0


def test_parse_document_empty_file():
    """上传空文件应返回 400"""
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("empty.docx", io.BytesIO(b""), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers={"X-API-Key": "password"},
    )
    assert resp.status_code == 400
    assert "为空" in resp.text or "empty" in resp.text.lower()


def test_parse_document_unsupported_extension():
    """上传不支持的扩展名应返回 400"""
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.txt", io.BytesIO(b"not a doc"), "text/plain")},
        headers={"X-API-Key": "password"},
    )
    assert resp.status_code == 400
    assert "不支持" in resp.text or "unsupported" in resp.text.lower()


def test_parse_document_missing_api_key():
    """缺少 API Key 应被认证中间件拦截"""
    resp = client.post(
        "/hybrid/parse_document",
        files={"file": ("test.docx", io.BytesIO(_make_sample_docx()), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert resp.status_code == 401


# ============================================
# 2. ui_tars_infer 端点测试
# ============================================
def test_ui_tars_infer_missing_api_key():
    """缺少 API Key 应被认证中间件拦截"""
    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={
            "screenshot_b64": "iVBORw0KGgo=",
            "screenshot_width": 100,
            "screenshot_height": 100,
            "instruction": "点击屏幕中央",
        },
    )
    assert resp.status_code == 401


def test_ui_tars_infer_validation_error():
    """缺少必填字段应返回 422"""
    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={"instruction": "点击屏幕中央"},  # 缺少 screenshot 字段
        headers={"X-API-Key": "password"},
    )
    assert resp.status_code == 422


def test_ui_tars_infer_model_switch_mock(monkeypatch):
    """mock model_manager，验证 UI-TARS 端点链路（不依赖真实 LM Studio）。

    该测试覆盖：请求校验、模型切换调用、LM Studio 调用被 mock、恢复默认模型。
    """
    import hybrid.router as hybrid_router

    called = {"switch": False, "restore": False, "lmstudio": False}

    class FakeModelManager:
        current_model_name = "qwen3.6"

        def switch_to_model(self, model_name: str, reason: str = ""):
            called["switch"] = True
            assert model_name == "ui-tars"
            return {"success": True}

        def restore_default_model(self, reason: str = ""):
            called["restore"] = True

    monkeypatch.setattr(hybrid_router, "model_manager", FakeModelManager())

    # mock httpx.AsyncClient.post 避免真实请求 LM Studio
    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [{"message": {"content": "Thought: 点击中央\nAction: click(point='<point>50 50</point>')"}}],
                "usage": {"total_tokens": 20},
            }

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            called["lmstudio"] = True
            return FakeResponse()

    monkeypatch.setattr(hybrid_router.httpx, "AsyncClient", FakeAsyncClient)

    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={
            "screenshot_b64": "iVBORw0KGgo=",
            "screenshot_width": 100,
            "screenshot_height": 100,
            "instruction": "点击屏幕中央",
        },
        headers={"X-API-Key": "password"},
    )

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data.get("raw_output") == "Thought: 点击中央\nAction: click(point='<point>50 50</point>')"
    assert data.get("model") == "ui-tars"
    assert data.get("model_switched") is True
    assert called["switch"]
    assert called["lmstudio"]
    assert called["restore"]


def test_ui_tars_infer_model_switch_failure(monkeypatch):
    """模型切换失败时应返回 503 且不应调用 LM Studio"""
    import hybrid.router as hybrid_router

    class FailingModelManager:
        current_model_name = "qwen3.6"

        def switch_to_model(self, model_name: str, reason: str = ""):
            return {"success": False, "error": "模型文件缺失"}

    monkeypatch.setattr(hybrid_router, "model_manager", FailingModelManager())
    called_lmstudio = {"v": False}

    class FakeAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            called_lmstudio["v"] = True
            return type("R", (), {"status_code": 200, "json": lambda: {"choices": []}})()

    monkeypatch.setattr(hybrid_router.httpx, "AsyncClient", FakeAsyncClient)

    resp = client.post(
        "/hybrid/ui_tars_infer",
        json={
            "screenshot_b64": "iVBORw0KGgo=",
            "screenshot_width": 100,
            "screenshot_height": 100,
            "instruction": "点击屏幕中央",
        },
        headers={"X-API-Key": "password"},
    )

    assert resp.status_code == 503
    assert "模型文件缺失" in resp.text
    assert not called_lmstudio["v"]


# ============================================
# 3. 路由挂载与公开路径测试
# ============================================
def _collect_route_paths(app) -> list:
    """递归收集 FastAPI 应用中所有路由路径（包括 APIRouter 子路由）"""
    paths = []
    for route in app.routes:
        if hasattr(route, "path") and route.path:
            paths.append(route.path)
        # APIRouter 被包装为 _IncludedRouter，内部路由在 original_router.routes
        if hasattr(route, "original_router") and route.original_router:
            paths.extend(_collect_route_paths(route.original_router))
        if hasattr(route, "routes"):
            paths.extend(_collect_route_paths(route))
    return paths


def test_hybrid_routes_exist():
    """确认 /hybrid 路由已正确挂载"""
    routes = _collect_route_paths(app)
    assert "/hybrid/parse_document" in routes
    assert "/hybrid/ui_tars_infer" in routes


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
