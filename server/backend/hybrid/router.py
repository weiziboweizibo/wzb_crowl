"""混合工具 FastAPI 路由

混合架构：客户端负责 IO（截图、文件上传、键鼠执行），
服务器负责 GPU 推理（UI-TARS 模型、文档解析）。

端点：
    POST /hybrid/ui_tars_infer    - UI-TARS 推理（模型切换 + 推理 + 恢复）
    POST /hybrid/parse_document   - 文档解析（接收上传文件 → docling/MinerU → Markdown）

认证：通过 APIKeyMiddleware 统一校验 X-API-Key / Bearer Token。
"""
import os
import sys
import time
import tempfile
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import httpx

# 确保能 import 主后端 config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg
from safety import get_logger

# 模型管理器（模块级导入，便于测试 mock）
from model_manager import model_manager

logger = get_logger("hybrid.router")

router = APIRouter(prefix="/hybrid", tags=["hybrid"])


# ============================================
# UI-TARS 推理端点
# ============================================

# UI-TARS 提示词模板（与客户端 ui_tars_executor.py 保持一致）
COMPUTER_USE_PROMPT = """You are a GUI agent. You are given a task and your action history, with screenshots. You need to perform actions to complete the task.

## Output Format (STRICT - always follow this exactly)

You MUST output EXACTLY one Thought line and one Action line, like this:

```
Thought: <your brief reasoning in Chinese>
Action: <one or more actions separated by spaces>
```

Do NOT add extra text, markdown code blocks, bullet points, or explanations outside these two lines.

## Action Space

Only use these exact action formats:

- click(point='<point>x1 y1</point>')
- left_double(point='<point>x1 y1</point>')
- right_single(point='<point>x1 y1</point>')
- drag(start_point='<point>x1 y1</point>', end_point='<point>x2 y2</point>')
- hotkey(key='ctrl c')
- type(content='xxx')
- scroll(point='<point>x1 y1</point>', direction='down')
- wait()
- finished(content='xxx')

Rules:
- Coordinates MUST be inside `<point>x y</point>` tags.
- `hotkey` keys are separated by a single space, lowercase (e.g. `key='ctrl c'`, `key='return'`).
- `type` content is a plain string (e.g. `type(content='记事本')`).
- End the whole task with `finished(content='...')`.

## Multi-Step Support

If the task has multiple steps, output ALL actions in ONE Action line, separated by single spaces. They will be executed sequentially.

Example for "open Notepad, type Hello, and save":
```
Thought: 我需要打开记事本、输入文字并保存。
Action: click(point='<point>100 1050</point>') type(content='记事本') hotkey(key='return') wait() type(content='Hello') hotkey(key='ctrl s') finished(content='记事本已创建并保存')
```

Use `wait()` after opening an app or before checking the result.

## User Instruction
{instruction}
"""


class UITarsInferRequest(BaseModel):
    """UI-TARS 推理请求"""
    screenshot_b64: str                    # 截图 base64 PNG
    screenshot_width: int                   # 截图宽度
    screenshot_height: int                  # 截图高度
    instruction: str                        # 自然语言指令
    history: Optional[List[Dict]] = None    # 之前的动作历史（可选）
    temperature: float = 0.7
    max_tokens: int = 512


class UITarsInferResponse(BaseModel):
    """UI-TARS 推理响应"""
    raw_output: str                         # UI-TARS 原始输出文本
    model: str                              # 使用的模型名
    duration_ms: float                      # 推理耗时（毫秒）
    model_switched: bool                    # 是否执行了模型切换


@router.post("/ui_tars_infer")
async def ui_tars_infer(req: UITarsInferRequest):
    """UI-TARS 推理端点（混合工具）

    流程：
    1. 接收客户端发来的截图（base64）+ 自然语言指令
    2. 切换到 ui-tars 模型（GPU 一次只加载一个模型）
    3. 调用 LM Studio 进行视觉推理
    4. 返回 UI-TARS 原始输出文本（客户端负责解析和执行动作）
    5. 恢复主模型（qwen3.6）

    客户端收到 raw_output 后，自行解析 Thought/Action 并用 pyautogui 执行。
    """
    call_start = time.time()
    model_switched = False

    logger.info(
        f"[ui_tars_infer] 收到推理请求: instruction={req.instruction[:80]!r}, "
        f"screenshot={req.screenshot_width}x{req.screenshot_height}, "
        f"b64_len={len(req.screenshot_b64)}"
    )

    # 1. 切换到 UI-TARS 模型
    ui_tars_model = "ui-tars"
    try:
        current = model_manager.current_model_name if hasattr(model_manager, "current_model_name") else None
        if current != ui_tars_model:
            logger.info(f"[ui_tars_infer] 切换模型: {current} → {ui_tars_model}")
            switch_result = model_manager.switch_to_model(ui_tars_model, reason="ui_tars_infer")
            if not switch_result.get("success", False):
                error_msg = f"UI-TARS 模型切换失败: {switch_result.get('error', '未知错误')}"
                logger.error(f"[ui_tars_infer] {error_msg}")
                raise HTTPException(status_code=503, detail=error_msg)
            model_switched = True
            logger.info(f"[ui_tars_infer] 模型切换成功: {ui_tars_model}")
        else:
            logger.info(f"[ui_tars_infer] UI-TARS 模型已加载，跳过切换")
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"UI-TARS 模型切换异常: {type(e).__name__}: {e}"
        logger.error(f"[ui_tars_infer] {error_msg}", exc_info=True)
        raise HTTPException(status_code=503, detail=error_msg)

    # 2. 构造消息（与客户端 ui_tars_executor.py 保持一致）
    prompt = COMPUTER_USE_PROMPT.replace("{instruction}", req.instruction)
    messages = [
        {"role": "system", "content": prompt},
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{req.screenshot_b64}",
                        "detail": "high"
                    }
                },
                {
                    "type": "text",
                    "text": f"屏幕截图尺寸: {req.screenshot_width}x{req.screenshot_height}。"
                            f"请基于此截图执行指令: {req.instruction}"
                }
            ]
        }
    ]
    if req.history:
        messages.extend(req.history)

    # 3. 调用 LM Studio
    lmstudio_url = f"http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}/v1/chat/completions"
    payload = {
        "model": "ui-tars",
        "messages": messages,
        "temperature": req.temperature,
        "max_tokens": req.max_tokens,
        "stream": False,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {cfg.API_KEY}",
    }

    raw_output = ""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(300.0)) as client:
            resp = await client.post(lmstudio_url, json=payload, headers=headers)
        if resp.status_code != 200:
            error_msg = f"LM Studio 返回错误 {resp.status_code}: {resp.text[:500]}"
            logger.error(f"[ui_tars_infer] {error_msg}")
            raise HTTPException(status_code=502, detail=error_msg)

        resp_data = resp.json()
        choices = resp_data.get("choices", [])
        if choices:
            raw_output = choices[0].get("message", {}).get("content", "") or ""
        logger.info(
            f"[ui_tars_infer] 推理完成: output_len={len(raw_output)}, "
            f"usage={resp_data.get('usage', {})}, "
            f"output_preview={raw_output[:120]!r}"
        )
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"LM Studio 调用异常: {type(e).__name__}: {e}"
        logger.error(f"[ui_tars_infer] {error_msg}", exc_info=True)
        raise HTTPException(status_code=502, detail=error_msg)

    # 4. 恢复主模型
    if model_switched:
        try:
            logger.info(f"[ui_tars_infer] 恢复主模型: {cfg.DEFAULT_MODEL}")
            model_manager.restore_default_model(reason="ui_tars_infer_done")
        except Exception as e:
            logger.error(f"[ui_tars_infer] 恢复主模型失败: {type(e).__name__}: {e}")

    duration_ms = round((time.time() - call_start) * 1000.0, 1)
    logger.info(f"[ui_tars_infer] 完成: duration_ms={duration_ms}, model_switched={model_switched}")

    return UITarsInferResponse(
        raw_output=raw_output,
        model="ui-tars",
        duration_ms=duration_ms,
        model_switched=model_switched,
    ).model_dump()


# ============================================
# 文档解析端点
# ============================================

class ParseDocumentResponse(BaseModel):
    """文档解析响应"""
    success: bool
    text: str = ""                          # 解析出的 Markdown 文本
    backend: str = ""                       # 使用的解析后端（docling/mineru）
    error: str = ""
    details: List[str] = []                 # 各后端的详细错误信息
    duration_ms: float = 0.0
    file_size: int = 0


@router.post("/parse_document")
async def parse_document(
    file: UploadFile = File(...),
    max_pages: int = Form(50),
    backend: str = Form("auto"),
):
    """文档解析端点（混合工具）

    流程：
    1. 接收客户端上传的文件（multipart/form-data）
    2. 保存到临时文件
    3. 调用 docling/MinerU 解析为 Markdown
    4. 返回解析结果
    5. 清理临时文件

    支持格式：.pdf .docx .doc .pptx .ppt .xlsx .xls .html .htm
    """
    call_start = time.time()

    # 读取上传文件
    file_content = await file.read()
    file_size = len(file_content)
    original_name = file.filename or "uploaded_document"

    logger.info(
        f"[parse_document] 收到文件: name={original_name}, size={file_size} bytes, "
        f"max_pages={max_pages}, backend={backend}"
    )

    if file_size == 0:
        raise HTTPException(status_code=400, detail="上传文件为空")

    # 检查文件扩展名
    allowed_exts = {
        ".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".html", ".htm",
        ".txt", ".md", ".py", ".js", ".json", ".yaml", ".yml", ".toml",
        ".css", ".xml", ".csv", ".tsv", ".log", ".ini", ".cfg",
        ".sh", ".bat", ".ps1", ".sql", ".java", ".c", ".cpp", ".h",
        ".go", ".rs", ".rb", ".php", ".vue", ".jsx", ".tsx", ".ts",
        ".r", ".lua", ".pl", ".swift", ".kt", ".scala", ".dart",
        ".conf", ".properties",
    }
    ext = Path(original_name).suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {ext}（支持: {', '.join(sorted(allowed_exts))}）"
        )

    # 保存到临时文件
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=ext, prefix="hybrid_parse_"
        ) as tmp:
            tmp.write(file_content)
            tmp_path = Path(tmp.name)

        logger.info(f"[parse_document] 临时文件: {tmp_path}")

        # 调用文档解析（在独立线程中执行，避免阻塞事件循环）
        result = await asyncio.to_thread(_parse_document_sync, str(tmp_path), backend, max_pages)

        duration_ms = round((time.time() - call_start) * 1000.0, 1)

        if result.get("error"):
            logger.warning(
                f"[parse_document] 解析失败: error={result['error'][:200]}, "
                f"details={result.get('details', [])}, "
                f"duration_ms={duration_ms}"
            )
            return ParseDocumentResponse(
                success=False,
                error=result["error"],
                details=result.get("details", []),
                duration_ms=duration_ms,
                file_size=file_size,
            ).model_dump()

        text = result.get("text", "")
        used_backend = result.get("backend", "unknown")
        logger.info(
            f"[parse_document] 解析成功: backend={used_backend}, "
            f"text_len={len(text)}, duration_ms={duration_ms}"
        )

        return ParseDocumentResponse(
            success=True,
            text=text,
            backend=used_backend,
            duration_ms=duration_ms,
            file_size=file_size,
        ).model_dump()

    except Exception as e:
        duration_ms = round((time.time() - call_start) * 1000.0, 1)
        error_msg = f"文档解析异常: {type(e).__name__}: {e}"
        logger.error(f"[parse_document] {error_msg}", exc_info=True)
        return ParseDocumentResponse(
            success=False,
            error=error_msg,
            duration_ms=duration_ms,
            file_size=file_size,
        ).model_dump()

    finally:
        # 清理临时文件
        if tmp_path and tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def _parse_document_sync(file_path: str, backend: str = "auto", max_pages: int = 50) -> Dict[str, Any]:
    """同步文档解析（在独立线程中调用）

    复用 server/backend/mcp/file_tools.py 中的解析逻辑。
    优先使用隔离虚拟环境，回退到本进程解析。
    返回包含详细错误信息的字典，便于定位依赖/模型问题。
    """
    details: List[str] = []
    try:
        # 尝试导入服务器端 file_tools 中的解析函数
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))
        from file_tools import (
            _parse_document_external,
            _parse_with_mineru,
            _parse_with_docling,
            _parse_docx_with_python_docx,
            _parse_pdf_with_pypdfium2,
            _parse_pdf_with_pdfplumber,
            _parse_text_file,
            _PARSE_DOCUMENT_TEXT_EXTS,
        )

        p = Path(file_path)
        ext_lower = p.suffix.lower()

        # 优先：纯文本文件直接本地读取
        if ext_lower in _PARSE_DOCUMENT_TEXT_EXTS:
            logger.info(f"[parse_document] 文本文件直接读取: file={p.name}")
            text_result = _parse_text_file(p)
            text = text_result.get("content") or text_result.get("text") if text_result else None
            if text_result and text_result.get("success") and text:
                return {"text": text, "backend": "read_file"}
            err = text_result.get("error", "文本读取失败") if text_result else "文本读取返回空"
            details.append(f"read_file: {err}")
            logger.warning(f"[parse_document] 文本读取失败: {err}")

        def _extract_text(result: Dict[str, Any]) -> Optional[str]:
            """统一读取 text/content 字段"""
            if not result:
                return None
            return result.get("text") or result.get("content")

        def _try_backend(name: str, result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            """统一检查解析结果：必须 success=True 且有有效文本"""
            text = _extract_text(result)
            if result.get("success") and text:
                return {"text": text, "backend": name}
            err = result.get("error", f"{name} 未返回有效文本") if result else f"{name} 返回空结果"
            details.append(f"{name}: {err}")
            return None

        # 优先：隔离虚拟环境
        ext_result = _parse_document_external(p, backend=backend)
        if ext_result is not None:
            backend_name = ext_result.get("backend", "external")
            ok = _try_backend(backend_name, ext_result)
            if ok:
                logger.info(f"[parse_document] 外部解析器成功: backend={backend_name}")
                return ok
            for d in ext_result.get("details") or []:
                details.append(f"external_detail: {d}")
            logger.warning(f"[parse_document] 外部解析器未成功: {details[-1][:200]}")
        else:
            details.append("external: 文档解析虚拟环境未创建或 Python 解释器不存在")

        # 回退 1：本进程 MinerU
        try:
            ok = _try_backend("mineru", _parse_with_mineru(p))
            if ok:
                return ok
        except Exception as e:
            details.append(f"mineru: {type(e).__name__}: {e}")
            logger.warning(f"[parse_document] MinerU 解析失败: {type(e).__name__}: {e}")

        # 回退 2：本进程 docling
        try:
            ok = _try_backend("docling", _parse_with_docling(p))
            if ok:
                return ok
        except Exception as e:
            details.append(f"docling: {type(e).__name__}: {e}")
            logger.warning(f"[parse_document] docling 解析失败: {type(e).__name__}: {e}")

        # 回退 3：轻量级 python-docx（仅 DOCX）
        if p.suffix.lower() == ".docx":
            try:
                ok = _try_backend("python-docx", _parse_docx_with_python_docx(p))
                if ok:
                    return ok
            except Exception as e:
                details.append(f"python-docx: {type(e).__name__}: {e}")
                logger.warning(f"[parse_document] python-docx 解析失败: {type(e).__name__}: {e}")

        # 回退 4：轻量级 PDF 解析器（pypdfium2 + pdfplumber）
        if p.suffix.lower() == ".pdf":
            try:
                ok = _try_backend("pypdfium2", _parse_pdf_with_pypdfium2(p))
                if ok:
                    return ok
            except Exception as e:
                details.append(f"pypdfium2: {type(e).__name__}: {e}")
                logger.warning(f"[parse_document] pypdfium2 解析失败: {type(e).__name__}: {e}")

            try:
                ok = _try_backend("pdfplumber", _parse_pdf_with_pdfplumber(p))
                if ok:
                    return ok
            except Exception as e:
                details.append(f"pdfplumber: {type(e).__name__}: {e}")
                logger.warning(f"[parse_document] pdfplumber 解析失败: {type(e).__name__}: {e}")

        return {
            "error": "所有解析后端均失败（MinerU + docling + python-docx + pypdfium2 + pdfplumber），请检查依赖和模型文件",
            "details": details,
        }

    except ImportError as e:
        return {"error": f"文档解析模块导入失败: {type(e).__name__}: {e}", "details": details}
    except Exception as e:
        return {"error": f"文档解析失败: {type(e).__name__}: {e}", "details": details}
