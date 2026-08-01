"""对话路由（FastAPI APIRouter）

端点：
  POST /chat          — 非流式对话
  POST /chat/stream   — SSE 流式对话（思考 / 回复分离）
  POST /chat/action   — 带工具调用的对话（SSE 流式）
  POST /chat/clear    — 清空对话历史
  GET  /chat/history  — 获取对话历史
  GET  /chat/context  — 获取当前 LLM 上下文信息

device_id 从请求头 X-Device-Id 获取（默认 "default"）。

SSE 流式响应格式：
  data: {"thinking_chunk": "..."}    # 思考片段
  data: {"reply_chunk": "..."}       # 回复片段
  data: {"tool_call": {...}}         # 工具调用事件
  data: {"reply": "..."}             # 完整回复
  data: [DONE]                       # 结束
"""
import json
import asyncio
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from datetime import datetime

from safety import get_logger
from prompts.system_prompt import get_system_prompt
from llm.client import get_llm_client, LOAD_SKILL_TOOL
from mcp_proxy.router import MCP_TOOL_SCHEMAS, normalize_tool_name
from sub_agent.runner import SUB_AGENT_TOOL_SCHEMA as _SUB_AGENT_TOOL_SCHEMA
import config as cfg

# SSE 批策略从配置读取，支持环境变量覆盖
SSE_BATCH_CHAR_THRESHOLD = getattr(cfg, "SSE_BATCH_CHAR_THRESHOLD", 128)
SSE_BATCH_FLUSH_INTERVAL_SEC = getattr(cfg, "SSE_BATCH_FLUSH_INTERVAL_MS", 60) / 1000.0
SSE_BATCH_MAX_AGE_SEC = getattr(cfg, "SSE_BATCH_MAX_AGE_MS", 120) / 1000.0

from .history import (
    save_message,
    get_history,
    clear_history,
    get_context_info,
    build_messages_for_llm,
)

logger = get_logger("chat.router")

router = APIRouter()

# 主事件循环引用（由 main.py startup_event 注入，避免 __main__ 与 main 模块重复导入导致 app 对象不一致）
_main_event_loop: Optional[asyncio.AbstractEventLoop] = None


def set_event_loop(loop: asyncio.AbstractEventLoop):
    """由主应用启动事件注入事件循环，供同步工具调用使用。"""
    global _main_event_loop
    _main_event_loop = loop
    logger.info(f"[chat.router] 主事件循环已注入: {loop}")


# ============================================
# 请求 / 响应模型
# ============================================
class ChatRequest(BaseModel):
    message: str
    images: Optional[List[dict]] = None  # [{"mime": "image/png", "base64": "..."}]
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    timestamp: Optional[str] = None  # 客户端本地时间，格式 YYYY-MM-DD HH:MM:SS


class ActionChatRequest(BaseModel):
    message: str
    enable_tools: bool = True
    max_steps: int = 1000  # 实际等同于不限制，仅作为死循环兜底
    images: Optional[List[dict]] = None
    timestamp: Optional[str] = None  # 客户端本地时间，格式 YYYY-MM-DD HH:MM:SS


class ChatResponse(BaseModel):
    full_response: str
    reply: str
    thinking: str = ""


# ============================================
# 工具函数
# ============================================
def _get_device_id(request: Request) -> str:
    """从请求头获取 device_id（默认 "default"）。"""
    return request.headers.get("X-Device-Id", "default")


def _sse(data: dict) -> str:
    """格式化 SSE 事件。"""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


async def _to_async_iter(sync_gen):
    """把同步生成器包装为异步迭代器（在线程池中执行）。

    额外对连续的 thinking_chunk / reply_chunk 进行合并，减少 SSE 事件数量
    与前端重渲染频率，避免高频小 chunk 导致的卡顿。

    批策略（自适应，从 config.py 读取，支持环境变量覆盖）：
      - 内容达到 CHAR_THRESHOLD 字符立即推送（默认 128，降低网络事件数量）
      - 距上次推送 FLUSH_INTERVAL_SEC 秒推送（默认 60ms，保证 ~16 次/秒 GUI 刷新）
      - 单个缓冲区最久保留 MAX_AGE_SEC 秒，避免低速生成时长时间无输出

    使用 finally 确保底层生成器被正确关闭，使生成器内部的 finally 块
    （如保存展示历史、记录 token usage）得以执行。
    """
    loop = asyncio.get_event_loop()
    buffer = None
    buffer_created = 0.0
    flush_interval_sec = SSE_BATCH_FLUSH_INTERVAL_SEC
    max_buffer_age_sec = SSE_BATCH_MAX_AGE_SEC
    char_threshold = SSE_BATCH_CHAR_THRESHOLD
    last_flush = loop.time()

    def _flush():
        nonlocal buffer, last_flush
        if buffer is None:
            return
        out = buffer
        buffer = None
        last_flush = loop.time()
        return out

    try:
        while True:
            event = await loop.run_in_executor(None, next, sync_gen)
            etype = event.get("type")
            now = loop.time()
            # 仅合并同类型文本 chunk，其他事件直接透传
            if etype in ("thinking_chunk", "reply_chunk"):
                if buffer is None:
                    buffer = event
                    buffer_created = now
                elif buffer.get("type") == etype:
                    buffer["content"] = buffer.get("content", "") + event.get("content", "")
                else:
                    yield _flush()
                    buffer = event
                    buffer_created = now
                content = buffer.get("content", "")
                age = now - buffer_created
                # 满足任一条件即推送：内容够多 / 距上次推送够久 / 缓冲区停留过久
                if (len(content) >= char_threshold or
                        (now - last_flush) >= flush_interval_sec or
                        age >= max_buffer_age_sec):
                    yield _flush()
                    await asyncio.sleep(0)
            else:
                if buffer is not None:
                    yield _flush()
                yield event
                await asyncio.sleep(0)
    except StopIteration:
        if buffer is not None:
            yield _flush()
    finally:
        try:
            sync_gen.close()
        except Exception:
            pass


# ============================================
# 端点
# ============================================
@router.post("", response_model=ChatResponse)
@router.post("/", response_model=ChatResponse, include_in_schema=False)
async def chat(req: ChatRequest, request: Request):
    """非流式对话

    流程：
      1. 构建 messages（system + 历史 + 当前消息）
      2. 调用 LLM 生成回复
      3. 保存用户消息和助手回复到 PostgreSQL
      4. 返回完整响应
    """
    device_id = _get_device_id(request)
    # 标记对话活跃（定时任务执行前会检查此状态，避免 LM Studio 单 slot 冲突）
    from safety.chat_activity import set_chat_active
    set_chat_active(device_id, True, "chat")
    try:
        system_prompt = get_system_prompt()
        messages = build_messages_for_llm(
            device_id=device_id,
            user_message=req.message,
            system_prompt=system_prompt,
            images=req.images,
            timestamp=req.timestamp,
        )

        # 调用 LLM（在线程池中执行避免阻塞事件循环）
        client = get_llm_client()
        result = await asyncio.to_thread(
            client.chat,
            messages,
            req.temperature,
            req.max_tokens,
        )

        # 保存对话到历史
        save_message(
            device_id=device_id,
            role="user",
            content=req.message,
            images=req.images,
        )
        save_message(
            device_id=device_id,
            role="assistant",
            content=result["full_response"],
            thinking=result.get("thinking"),
            tokens_used=result.get("usage", {}).get("total_tokens"),
        )

        logger.info(f"[chat] 对话完成: device={device_id}, 回复长度={len(result['reply'])}")

        # 异步提取记忆（后台线程，不阻塞响应）
        try:
            from memory.extractor import extract_and_store_async
            # reply 可能为空（思考模式下 message.content 可能全在 reasoning_content 中）
            # 用 full_response → thinking 逐级兜底
            assistant_content = result["reply"] or result.get("full_response", "") or result.get("thinking", "")
            extract_and_store_async(req.message, assistant_content, result.get("thinking"))
        except Exception as e:
            logger.warning(f"[chat] 记忆提取启动失败: {type(e).__name__}: {e}")

        return ChatResponse(
            full_response=result["full_response"],
            reply=result["reply"],
            thinking=result.get("thinking", ""),
        )
    except Exception as e:
        logger.error(f"[chat] 对话失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"对话失败: {type(e).__name__}: {str(e)[:200]}",
        )
    finally:
        # 无论成功或失败，都清除对话活跃状态
        set_chat_active(device_id, False, "chat")


@router.post("/stream")
async def chat_stream(req: ChatRequest, request: Request):
    """SSE 流式对话

    SSE 事件：
      data: {"thinking_chunk": "..."}   # 思考片段
      data: {"reply_chunk": "..."}      # 回复片段
      data: {"done": true}             # 结束
      data: {"error": "..."}            # 错误
    """
    device_id = _get_device_id(request)
    # 标记对话活跃（定时任务执行前会检查此状态）
    from safety.chat_activity import set_chat_active
    set_chat_active(device_id, True, "chat_stream")

    async def event_generator():
        try:
            system_prompt = get_system_prompt()
            messages = build_messages_for_llm(
                device_id=device_id,
                user_message=req.message,
                system_prompt=system_prompt,
                images=req.images,
                timestamp=req.timestamp,
            )

            client = get_llm_client()
            full_response = ""
            thinking_text = ""

            # 同步生成器 → 异步迭代
            sync_gen = client.chat_stream(
                messages,
                temperature=req.temperature,
                max_tokens=req.max_tokens,
            )
            async for event in _to_async_iter(sync_gen):
                etype = event.get("type")
                content = event.get("content", "")

                if etype == "thinking_chunk":
                    thinking_text += content
                    yield _sse({"thinking_chunk": content})

                elif etype == "reply_chunk":
                    full_response += content
                    yield _sse({"reply_chunk": content})

                elif etype == "usage":
                    # 保存对话到历史（流结束后）
                    save_message(
                        device_id=device_id,
                        role="user",
                        content=req.message,
                        images=req.images,
                    )
                    save_message(
                        device_id=device_id,
                        role="assistant",
                        content=full_response,
                        thinking=thinking_text,
                        tokens_used=event.get("total_tokens"),
                    )
                    logger.info(
                        f"[chat/stream] 完成: device={device_id}, "
                        f"回复长度={len(full_response)}, 思考长度={len(thinking_text)}"
                    )
                    # 异步提取记忆（后台线程，不阻塞响应）
                    try:
                        from memory.extractor import extract_and_store_async
                        extract_and_store_async(req.message, full_response, thinking_text)
                    except Exception as e:
                        logger.warning(f"[chat/stream] 记忆提取启动失败: {type(e).__name__}: {e}")

            yield _sse({"done": True})

        except Exception as e:
            logger.error(f"[chat/stream] 失败: {type(e).__name__}: {e}")
            yield _sse({"error": f"{type(e).__name__}: {str(e)[:200]}"})
        finally:
            # 无论成功或失败，都清除对话活跃状态
            set_chat_active(device_id, False, "chat_stream")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/action")
async def chat_action(req: ActionChatRequest, request: Request):
    """带工具调用的对话（SSE 流式）

    SSE 事件：
      data: {"thinking_chunk": "..."}      # 思考片段（流式）
      data: {"reply_chunk": "..."}         # 回复片段（流式）
      data: {"thinking": "..."}            # 完整思考文本
      data: {"tool_calling": "...", "args": {...}}  # 即将调用工具
      data: {"tool_result": {...}, "tool_name": "..."}  # 工具返回
      data: {"reply": "..."}               # 最终完整回复
      data: {"done": true, "actions": [...]}  # 结束
      data: {"error": "..."}               # 错误

    工具调用走 Phase 3 的 MCP WebSocket 回调，本端点暂留占位：
    当 enable_tools=True 且没有可用的 MCP 工具时，自动降级到普通流式对话。
    """
    device_id = _get_device_id(request)
    # 标记对话活跃（定时任务执行前会检查此状态，避免 LM Studio 单 slot 冲突）
    from safety.chat_activity import set_chat_active
    set_chat_active(device_id, True, "chat_action")

    async def event_generator():
        try:
            logger.info(
                f"[chat/action] 收到请求: device={device_id}, "
                f"enable_tools={req.enable_tools}, message_len={len(req.message)}"
            )
            system_prompt = get_system_prompt()
            messages = build_messages_for_llm(
                device_id=device_id,
                user_message=req.message,
                system_prompt=system_prompt,
                images=req.images,
                timestamp=req.timestamp,
            )

            client = get_llm_client()

            # 工具列表：使用 MCP 路由中已注册的工具 schema（避免在 __main__ 执行时重复导入 main 模块）
            mcp_tools = list(MCP_TOOL_SCHEMAS) if MCP_TOOL_SCHEMAS else []

            if not req.enable_tools or not mcp_tools:
                # 降级为普通流式对话
                logger.info(
                    f"[chat/action] 降级为普通对话: device={device_id}, "
                    f"enable_tools={req.enable_tools}, mcp_tools={len(mcp_tools)}"
                )
                full_response = ""
                thinking_text = ""
                saved = False

                sync_gen = client.chat_stream(messages)
                async for event in _to_async_iter(sync_gen):
                    etype = event.get("type")
                    content = event.get("content", "")
                    if etype == "thinking_chunk":
                        thinking_text += content
                        yield _sse({"thinking_chunk": content})
                    elif etype == "reply_chunk":
                        full_response += content
                        yield _sse({"reply_chunk": content})
                    elif etype == "usage":
                        save_message(
                            device_id=device_id,
                            role="user",
                            content=req.message,
                            images=req.images,
                        )
                        save_message(
                            device_id=device_id,
                            role="assistant",
                            content=full_response,
                            thinking=thinking_text,
                            tokens_used=event.get("total_tokens"),
                        )
                        saved = True

                # 兜底：即使未收到 usage 事件也保存历史
                if not saved:
                    save_message(
                        device_id=device_id,
                        role="user",
                        content=req.message,
                        images=req.images,
                    )
                    save_message(
                        device_id=device_id,
                        role="assistant",
                        content=full_response,
                        thinking=thinking_text,
                    )

                yield _sse({"reply": full_response})

                # 异步提取记忆（后台线程，不阻塞响应）
                if full_response:
                    try:
                        from memory.extractor import extract_and_store_async
                        extract_and_store_async(req.message, full_response, thinking_text)
                    except Exception as e:
                        logger.warning(f"[chat/action] 记忆提取启动失败(降级模式): {type(e).__name__}: {e}")

                yield _sse({"done": True, "actions": []})
                return

            # 有工具可用：合并 MCP 工具 + load_skill 工具 + sub_agent 工具
            tools = list(mcp_tools) + [LOAD_SKILL_TOOL, _SUB_AGENT_TOOL_SCHEMA]

            def _sync_call_mcp_tool(tool_name: str, args: dict, timeout: int = 60) -> dict:
                """在同步上下文中通过 MCP WebSocket 调用客户端工具。

                工具调用循环运行在线程池中，因此需要借助主事件循环完成异步调用。
                使用模块级 _main_event_loop，避免 __main__ 与 main 模块导入导致 app 对象不一致。

                Args:
                    tool_name: 客户端工具名称
                    args: 工具参数
                    timeout: 超时秒数（默认 60，大型任务可增大）
                """
                from mcp_proxy.websocket_manager import get_connection_manager

                loop = _main_event_loop
                if loop is None:
                    logger.warning(f"[chat/action] 主事件循环未初始化，无法调用工具 {tool_name}")
                    return {"error": "主事件循环未初始化"}

                manager = get_connection_manager()
                if not manager.is_connected(device_id):
                    connected = manager.get_connected_devices()
                    logger.warning(
                        f"[chat/action] 设备 {device_id} 未通过 WebSocket 连接，"
                        f"无法执行工具 {tool_name}；"
                        f"当前已连接设备: {list(connected) if connected else '无'}"
                    )
                    return {
                        "error": (
                            f"桌面客户端未连接（设备 {device_id}），无法执行工具 {tool_name}。"
                            f"请确保桌面客户端已启动并连接到服务器。"
                            f"当前已连接设备: {list(connected) if connected else '无'}"
                        ),
                        "tool_name": tool_name,
                        "connected_devices": list(connected),
                    }

                async def _call():
                    return await manager.call_tool(device_id, tool_name, args, timeout=timeout)

                try:
                    future = asyncio.run_coroutine_threadsafe(_call(), loop)
                    return future.result(timeout=timeout + 10)
                except Exception as e:
                    logger.error(
                        f"[chat/action] WebSocket 工具调用失败: {tool_name}: "
                        f"{type(e).__name__}: {e}"
                    )
                    return {"error": f"{type(e).__name__}: {str(e)}"}


            def _sync_call_deep_search(args: dict, sub_event_handler=None) -> dict:
                """在同步上下文中调用深度搜索（复用主模型 qwen3.6，通过独立 messages 数组实现上下文隔离）。

                主模型调用 deep_search 工具后，本函数接管：
                  1. 调用 DeepSearchOrchestrator.deep_search()
                  2. 主模型通过工具调用循环执行多次 web_search（最多 64 条/次）
                  3. 每次搜索排除本轮已搜过的 URL（不重复）
                  4. 当主模型认为信息充足时，写一份结构化报告
                  5. 返回报告给主模型（主对话上下文中看到的是最终报告）

                上下文隔离：deep_search 内部使用全新的 messages 数组，与主对话完全独立。
                联网搜索不依赖客户端 WebSocket，直接在服务器端执行。

                Args:
                    args: 工具参数
                    sub_event_handler: 可选回调，接收 deep_search 内部产生的子事件
                        {"type": "thinking"/"tool_start"/"tool_result"/"reply", ...}
                """
                from search.deep_search import get_deep_search_orchestrator

                query = args.get("query", "") if args else ""
                if not query:
                    return {"error": "搜索查询不能为空"}

                language = args.get("language", "zh-CN") or "zh-CN"
                max_rounds = args.get("max_rounds", 8) or 8
                results_per_search = args.get("results_per_search", 32) or 32

                try:
                    orchestrator = get_deep_search_orchestrator()
                    result = orchestrator.deep_search(
                        query=query,
                        language=language,
                        max_rounds=max_rounds,
                        results_per_search=results_per_search,
                        event_callback=sub_event_handler,
                    )
                    if "error" in result:
                        logger.warning(f"[chat/action] 深度搜索失败: {result['error']}")
                        return {"error": result["error"]}

                    logger.info(
                        f"[chat/action] 深度搜索完成: query='{query}', "
                        f"轮次={result.get('rounds_used', 0)}, "
                        f"URLs={result.get('total_urls', 0)}, "
                        f"报告长度={len(result.get('report', ''))}"
                    )
                    # 返回报告给主模型
                    return {
                        "ok": True,
                        "query": result.get("query", query),
                        "report": result.get("report", ""),
                        "summary": result.get("summary", ""),
                        "rounds_used": result.get("rounds_used", 0),
                        "total_urls": result.get("total_urls", 0),
                        "search_queries": result.get("search_queries", []),
                        "elapsed_seconds": result.get("elapsed_seconds", 0),
                    }
                except Exception as e:
                    logger.error(f"[chat/action] 深度搜索异常: {type(e).__name__}: {e}")
                    return {"error": f"{type(e).__name__}: {str(e)}"}


            def _sync_call_web_search(args: dict) -> dict:
                """在服务器本地执行 web_search（直接调用服务器 SearXNG，不回调客户端）。

                SearXNG 运行在服务器上（XXX.XX.XX.XX:8888），客户端没有 SearXNG 实例。
                所以 web_search 必须在服务器本地执行，不能通过 WebSocket 回调到客户端。
                """
                from search.searxng_client import get_searxng_client

                # 类型防御：模型可能传 list 类型的参数
                def _coerce_str(val, default=""):
                    if val is None:
                        return default
                    if isinstance(val, str):
                        return val
                    if isinstance(val, list):
                        for item in val:
                            if isinstance(item, str):
                                return item
                        return default
                    return str(val)

                query = _coerce_str(args.get("query", "")).strip()
                if not query:
                    return {"error": "query 不能为空"}

                categories = _coerce_str(args.get("categories", "general"), "general") or "general"
                language = _coerce_str(args.get("language", "zh-CN"), "zh-CN") or "zh-CN"
                time_range = _coerce_str(args.get("time_range", ""), "")
                max_results = args.get("max_results", 5)
                try:
                    max_results = int(max_results)
                except (TypeError, ValueError):
                    max_results = 5
                max_results = max(1, min(max_results, 64))

                # engines 参数：模型可指定搜索引擎，留空使用默认引擎
                engines_str = _coerce_str(args.get("engines", ""), "")
                engines_list = None
                if engines_str:
                    engines_list = [e.strip() for e in engines_str.split(",") if e.strip()]

                try:
                    client = get_searxng_client()
                    result = client.search(
                        query=query,
                        categories=categories,
                        language=language,
                        time_range=time_range,
                        max_results=max_results,
                        exclude_urls=None,
                        engines=engines_list,
                    )
                    if "error" in result:
                        logger.warning(f"[chat/action] web_search 失败: {result['error']}")
                        return {"error": result["error"], "query": query}

                    logger.info(
                        f"[chat/action] web_search 完成: query='{query}', "
                        f"返回 {result.get('result_count', 0)} 条, "
                        f"耗时={result.get('elapsed_ms', 0)}ms"
                    )
                    return {
                        "query": query,
                        "categories": categories,
                        "language": language,
                        "result_count": result.get("result_count", 0),
                        "results": result.get("results", []),
                        "suggestions": result.get("suggestions", [])[:5],
                        "unresponsive_engines": result.get("unresponsive_engines", [])[:5],
                    }
                except Exception as e:
                    logger.error(f"[chat/action] web_search 异常: {type(e).__name__}: {e}")
                    return {"error": f"{type(e).__name__}: {str(e)}", "query": query}


            def _sync_call_create_task(args: dict) -> dict:
                """创建定时任务（服务器本地执行）

                解析 scheduled_time 参数，转换为 epoch 毫秒，存入数据库。
                支持 '年/月/日/时/分/秒' 和 '时/分/秒' 两种格式。
                """
                import uuid
                from datetime import datetime
                from storage.postgres import create_task as db_create_task

                content = str(args.get("content", "")).strip()
                if not content:
                    return {"error": "content 不能为空"}

                scheduled_time = str(args.get("scheduled_time", "")).strip()
                if not scheduled_time:
                    return {"error": "scheduled_time 不能为空"}

                title = str(args.get("title", "")).strip() or None

                # 解析时间字符串
                now = datetime.now()
                try:
                    parts = scheduled_time.split("/")
                    parts = [int(p) for p in parts]
                    if len(parts) == 6:
                        # 年/月/日/时/分/秒
                        year, month, day, hour, minute, second = parts
                        scheduled_dt = datetime(year, month, day, hour, minute, second)
                    elif len(parts) == 5:
                        # 年/月/日/时/分（秒默认 0）
                        year, month, day, hour, minute = parts
                        scheduled_dt = datetime(year, month, day, hour, minute, 0)
                    elif len(parts) == 3:
                        # 时/分/秒（今天的指定时间）
                        hour, minute, second = parts
                        scheduled_dt = datetime(now.year, now.month, now.day, hour, minute, second)
                        # 如果今天的时间已过，排到明天
                        if scheduled_dt <= now:
                            from datetime import timedelta
                            scheduled_dt += timedelta(days=1)
                    elif len(parts) == 2:
                        # 时/分（今天的指定时间，秒默认 0）
                        hour, minute = parts
                        scheduled_dt = datetime(now.year, now.month, now.day, hour, minute, 0)
                        if scheduled_dt <= now:
                            from datetime import timedelta
                            scheduled_dt += timedelta(days=1)
                    else:
                        return {"error": f"scheduled_time 格式错误：'{scheduled_time}'，应为 '年/月/日/时/分/秒' 或 '时/分/秒'"}
                except (ValueError, TypeError) as e:
                    return {"error": f"scheduled_time 解析失败: {type(e).__name__}: {e}"}

                scheduled_at_ms = int(scheduled_dt.timestamp() * 1000)
                if scheduled_at_ms <= int(now.timestamp() * 1000):
                    return {"error": f"计划执行时间已过: {scheduled_dt.strftime('%Y-%m-%d %H:%M:%S')}"}

                task_id = str(uuid.uuid4())
                try:
                    task = db_create_task(
                        device_id=device_id,
                        task_id=task_id,
                        content=content,
                        scheduled_at=scheduled_at_ms,
                        title=title,
                    )
                    logger.info(
                        f"[chat/action] 任务创建成功: task_id={task_id}, "
                        f"title={title}, scheduled_at={scheduled_dt.strftime('%Y-%m-%d %H:%M:%S')}, "
                        f"device={device_id}"
                    )
                    return {
                        "status": "created",
                        "task_id": task_id,
                        "title": title or content[:50],
                        "content": content,
                        "scheduled_at": scheduled_at_ms,
                        "scheduled_time_str": scheduled_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "message": f"任务已创建，将在 {scheduled_dt.strftime('%Y-%m-%d %H:%M:%S')} 自动执行",
                    }
                except Exception as e:
                    logger.error(f"[chat/action] 创建任务失败: {type(e).__name__}: {e}")
                    return {"error": f"创建任务失败: {type(e).__name__}: {str(e)}"}


            def _sync_call_list_tasks(args: dict) -> dict:
                """查看任务列表（服务器本地执行）"""
                from storage.postgres import get_tasks

                status = str(args.get("status", "")).strip() or None
                tasks = get_tasks(device_id=device_id, status=status, limit=50)

                logger.info(
                    f"[chat/action] 查看任务列表: device={device_id}, "
                    f"status={status}, 返回 {len(tasks)} 条"
                )

                # 格式化任务摘要供模型理解
                task_summaries = []
                for t in tasks:
                    scheduled_dt = datetime.fromtimestamp(t["scheduled_at"] / 1000)
                    task_summaries.append({
                        "task_id": t["task_id"],
                        "title": t.get("title", ""),
                        "content": t["content"],
                        "scheduled_time": scheduled_dt.strftime("%Y-%m-%d %H:%M:%S"),
                        "status": t["status"],
                    })

                return {
                    "total": len(tasks),
                    "tasks": task_summaries,
                    "message": f"共 {len(tasks)} 个任务" + (f"（状态: {status}）" if status else ""),
                }


            def _sync_call_cancel_task(args: dict) -> dict:
                """取消任务（服务器本地执行）"""
                from storage.postgres import cancel_task as db_cancel_task

                task_id = str(args.get("task_id", "")).strip()
                if not task_id:
                    return {"error": "task_id 不能为空"}

                success = db_cancel_task(task_id, device_id)
                if success:
                    logger.info(f"[chat/action] 任务取消成功: task_id={task_id}, device={device_id}")
                    return {"status": "cancelled", "task_id": task_id, "message": "任务已取消"}
                else:
                    return {"error": "取消失败（任务不存在或状态非 pending）"}

            def _sync_call_openclaw_chat(args: dict) -> dict:
                """调用 OpenClaw 助手（服务器本地执行，通过 CLI 桥接）

                OpenClaw 是多渠道 AI 网关，连接微信、邮箱、飞书等消息平台。
                此函数通过 OpenClawBridge 单例调用 OpenClaw CLI，无需客户端 WebSocket。
                """
                message = str(args.get("message", "")).strip()
                if not message:
                    return {"error": "message 不能为空"}

                session_id = args.get("session_id") or None
                if session_id:
                    session_id = str(session_id).strip() or None

                logger.info(
                    f"[chat/action] 调用 OpenClaw: message_len={len(message)}, "
                    f"session_id={session_id or '无'}"
                )

                loop = _main_event_loop
                if loop is None:
                    logger.error("[chat/action] 主事件循环未初始化，无法调用 OpenClaw")
                    return {"error": "主事件循环未初始化，无法调用 OpenClaw"}

                try:
                    from openclaw.bridge import get_bridge
                    bridge = get_bridge()

                    async def _call():
                        return await bridge.chat(message, session_id=session_id)

                    future = asyncio.run_coroutine_threadsafe(_call(), loop)
                    result = future.result(timeout=240)  # OpenClaw CLI 默认超时 180s + 缓冲

                    if result.ok:
                        logger.info(
                            f"[chat/action] OpenClaw 调用成功: "
                            f"content_len={len(result.content)}, "
                            f"session_id={result.session_id or '无'}, "
                            f"elapsed={result.elapsed_ms}ms"
                        )
                        return {
                            "ok": True,
                            "content": result.content,
                            "session_id": result.session_id,
                            "elapsed_ms": result.elapsed_ms,
                        }
                    else:
                        logger.warning(f"[chat/action] OpenClaw 调用失败: {result.error[:200]}")
                        return {
                            "ok": False,
                            "error": result.error or "OpenClaw 调用失败（未知错误）",
                            "elapsed_ms": result.elapsed_ms,
                        }
                except Exception as e:
                    logger.error(f"[chat/action] OpenClaw 调用异常: {type(e).__name__}: {e}")
                    return {"error": f"OpenClaw 调用异常: {type(e).__name__}: {str(e)[:200]}"}


            def _sync_call_claude_code(args: dict) -> dict:
                """调用 Claude Code（cc-haha 封装）完成大型项目任务

                服务器端翻译层：将统一的 claude_code 工具调用翻译为客户端的
                claude_create_session（新建会话）或 claude_send_message（续接会话），
                通过 WebSocket 转发到桌面客户端执行。

                cc-haha 运行在客户端本地（需要 Bun 运行时和 cc-haha-main 项目），
                服务器无法直接调用，必须通过 WebSocket 转发。
                """
                project_path = str(args.get("project_path", "")).strip()
                if not project_path:
                    return {"error": "project_path 不能为空"}

                message = str(args.get("message", "")).strip()
                if not message:
                    return {"error": "message 不能为空"}

                session_id = args.get("session_id") or None
                if session_id:
                    session_id = str(session_id).strip() or None

                # Claude Code 任务可能耗时很久（大型项目可能 10+ 分钟），使用 600 秒超时
                CLAUDE_CODE_TIMEOUT = 600

                # ---- 模型调度：切换到 Claude Code 专用模型（Qwythos）----
                # cc-haha 通过 Anthropic 兼容端点调用服务器 LM Studio，
                # 必须在 cc-haha 发起请求前确保 Qwythos 已加载到 GPU。
                # 利用 page cache 加速切换（模型文件保留在 RAM 中，不从硬盘加载）。
                model_switched = False
                claude_model = getattr(cfg, "CLAUDE_CODE_MODEL", "qwythos")
                try:
                    from model_manager import model_manager
                    if claude_model and claude_model != cfg.DEFAULT_MODEL:
                        logger.info(
                            f"[chat/action] Claude Code 模型调度: 切换到 {claude_model}"
                        )
                        switch_result = model_manager.switch_to_model(
                            claude_model, reason="claude_code"
                        )
                        model_switched = switch_result.get("success", False)
                        if not model_switched:
                            error_msg = (
                                f"Claude Code 专用模型 {claude_model} 切换失败: "
                                f"{switch_result.get('error', '未知错误')}。"
                                f"请检查 LM Studio 状态或模型文件。"
                            )
                            logger.error(f"[chat/action] {error_msg}")
                            return {"error": error_msg}
                        logger.info(
                            f"[chat/action] 模型切换完成: {claude_model}, "
                            f"结果={switch_result}"
                        )
                    else:
                        # 目标模型就是主模型，确认当前已有模型在运行
                        if not model_manager.is_running:
                            return {
                                "error": (
                                    f"Claude Code 模型 {claude_model} 与主模型相同，"
                                    f"但当前没有模型在运行，无法调用 Claude Code。"
                                )
                            }
                        model_switched = True
                except Exception as e:
                    error_msg = (
                        f"Claude Code 模型调度异常: {type(e).__name__}: {e}"
                    )
                    logger.error(f"[chat/action] {error_msg}")
                    return {"error": error_msg}

                # ---- 通过 WebSocket 调用客户端 cc-haha ----
                try:
                    if session_id:
                        # 续接已有会话 → claude_send_message
                        logger.info(
                            f"[chat/action] Claude Code 续接会话: "
                            f"project={project_path}, session={session_id}, "
                            f"message_len={len(message)}"
                        )
                        translated_args = {
                            "session_id": session_id,
                            "message": message,
                            "project_path": project_path,
                        }
                        result = _sync_call_mcp_tool(
                            "claude_send_message", translated_args, timeout=CLAUDE_CODE_TIMEOUT
                        )
                    else:
                        # 创建新会话 → claude_create_session
                        logger.info(
                            f"[chat/action] Claude Code 创建新会话: "
                            f"project={project_path}, message_len={len(message)}"
                        )
                        translated_args = {
                            "project_path": project_path,
                            "first_message": message,
                        }
                        result = _sync_call_mcp_tool(
                            "claude_create_session", translated_args, timeout=CLAUDE_CODE_TIMEOUT
                        )
                finally:
                    # ---- 模型调度：恢复主模型 ----
                    # Claude Code 调用结束后（无论成功失败），将 GPU 还给主模型。
                    # 主模型文件已在 page cache 中，重载不走硬盘 IO。
                    if model_switched:
                        try:
                            from model_manager import model_manager
                            logger.info(
                                f"[chat/action] Claude Code 模型调度: 恢复主模型 {cfg.DEFAULT_MODEL}"
                            )
                            model_manager.restore_default_model(
                                reason="claude_code_done"
                            )
                        except Exception as e:
                            logger.error(
                                f"[chat/action] 恢复主模型失败: {type(e).__name__}: {e}"
                            )

                # 统一结果格式，方便 LLM 理解
                if isinstance(result, dict) and "error" not in result:
                    logger.info(
                        f"[chat/action] Claude Code 调用完成: "
                        f"session_id={result.get('session_id', '未知')}, "
                        f"success={result.get('success', '未知')}"
                    )
                else:
                    logger.warning(
                        f"[chat/action] Claude Code 调用失败: "
                        f"{str(result.get('error', result))[:200] if isinstance(result, dict) else str(result)[:200]}"
                    )

                return result


            def _sync_call_sub_agent(args: dict, sub_event_handler: Optional[callable] = None) -> dict:
                """在同步上下文中启动子 Agent 执行独立任务。

                子 Agent 拥有独立的上下文（独立 messages 数组），但与主 Agent
                共享长期记忆（同一 device_id）、工具集和模型服务。

                子 Agent 的工具调用通过 dispatch_tool 在主事件循环上调度，
                支持 MCP WebSocket 工具、服务器端工具和递归 sub_agent 调用。

                Args:
                    args: 工具参数
                        - task: 任务内容（必填）
                        - system_prompt: 子 Agent 系统提示词（必填）
                        - model: 模型名（默认 qwen3.6）
                        - max_steps: 最大工具调用轮次（默认 30）
                        - enable_thinking: 是否启用思考模式（默认 False）
                        - list_models_only: 仅列出可用模型（默认 False）
                    sub_event_handler: 子事件回调函数，用于流式透传子 Agent 的
                        思考/回复/工具调用事件到前端（可选）

                Returns:
                    {"reply": str, "steps": int, "elapsed": float, "model": str, "agent_id": str}
                    或 {"models": [...]}（list_models_only=true 时）
                    或 {"error": str}
                """
                from sub_agent.runner import sync_run_sub_agent, list_available_models

                # 仅列出可用模型
                if args.get("list_models_only", False):
                    return {"models": list_available_models()}

                task = str(args.get("task", "")).strip()
                system_prompt = str(args.get("system_prompt", "")).strip()
                if not task:
                    return {"error": "task 不能为空"}
                if not system_prompt:
                    return {"error": "system_prompt 不能为空"}

                model = str(args.get("model", "qwen3.6")).strip() or "qwen3.6"
                max_steps = int(args.get("max_steps", 30))
                enable_thinking = bool(args.get("enable_thinking", False))

                # 获取主事件循环
                loop = _main_event_loop
                if loop is None:
                    return {"error": "主事件循环未初始化，无法启动子 Agent"}

                logger.info(
                    f"[chat/action] 启动子 Agent: model={model}, max_steps={max_steps}, "
                    f"thinking={enable_thinking}, device={device_id}, task_len={len(task)}, "
                    f"streaming={'on' if sub_event_handler else 'off'}"
                )

                # 在当前线程同步执行（chat_with_tools_iter 已在线程池中）
                # 传递 sub_event_handler 作为 event_callback，实现流式事件透传
                return sync_run_sub_agent(
                    task=task,
                    system_prompt=system_prompt,
                    model=model,
                    max_steps=max_steps,
                    device_id=device_id,
                    main_loop=loop,
                    depth=1,
                    enable_thinking=enable_thinking,
                    event_callback=sub_event_handler,
                )


            def _extract_execute_action_sub_events(result: Any, handler: callable) -> None:
                """从 execute_action 结果中提取子事件（思考、每个 action 的执行过程）。"""
                if not isinstance(result, dict):
                    return
                thought = result.get("thought", "")
                if thought:
                    handler({"type": "thinking", "content": str(thought)})
                for i, action in enumerate(result.get("actions", []) or []):
                    if not isinstance(action, dict):
                        continue
                    action_type = action.get("action_type") or f"action_{i + 1}"
                    handler({
                        "type": "tool_start",
                        "name": action_type,
                        "args": action.get("action_inputs") or {},
                    })
                    handler({
                        "type": "tool_result",
                        "name": action_type,
                        "result": {
                            "executed": action.get("executed", False),
                            "error": action.get("error"),
                        },
                    })

            def _extract_claude_code_sub_events(result: Any, handler: callable) -> None:
                """从 claude_code 结果中提取子事件（结果摘要作为子回复）。"""
                if not isinstance(result, dict):
                    return
                if result.get("error"):
                    handler({
                        "type": "tool_result",
                        "name": "claude_code",
                        "result": {"error": result["error"]},
                    })
                    return
                result_text = result.get("result", "")
                if result_text:
                    summary = result_text[:800] + ("..." if len(result_text) > 800 else "")
                    handler({"type": "reply", "content": summary})

            # 工具执行器：load_skill / deep_search / web_search / openclaw_chat / claude_code 本地处理，其他工具通过 MCP WebSocket 回调到客户端
            def tool_executor(name, args, sub_event_handler=None):
                # 工具名近似匹配容错：模型有时会输出 web-search / claude / search 等近似名，
                # 这里统一规范化为标准工具名，避免因工具名拼写差异导致调用失败。
                original_name = name
                try:
                    normalized = normalize_tool_name(name)
                    if normalized != original_name:
                        logger.info(
                            f"[chat/action] 工具名规范化: {original_name!r} → {normalized!r}"
                        )
                        name = normalized
                except Exception as e:
                    logger.warning(
                        f"[chat/action] 工具名规范化失败，使用原名 {original_name!r}: "
                        f"{type(e).__name__}: {e}"
                    )

                if name == "load_skill":
                    from prompts.system_prompt import load_skill
                    skill_name = args.get("name", "") if args else ""
                    content = load_skill(skill_name)
                    if content:
                        logger.info(f"[chat/action] 加载技能: {skill_name} ({len(content)} 字)")
                        return {"status": "loaded", "skill": skill_name, "content": content}
                    logger.warning(f"[chat/action] 技能不存在: {skill_name}")
                    return {"error": f"技能 '{skill_name}' 不存在"}

                if name == "deep_search":
                    logger.info(f"[chat/action] 调用深度搜索: {args}")
                    return _sync_call_deep_search(args, sub_event_handler)

                if name == "web_search":
                    logger.info(f"[chat/action] 调用联网搜索（服务器本地）: {args}")
                    return _sync_call_web_search(args)

                if name == "create_task":
                    logger.info(f"[chat/action] 创建定时任务: {args}")
                    return _sync_call_create_task(args)

                if name == "list_tasks":
                    logger.info(f"[chat/action] 查看任务列表: {args}")
                    return _sync_call_list_tasks(args)

                if name == "cancel_task":
                    logger.info(f"[chat/action] 取消任务: {args}")
                    return _sync_call_cancel_task(args)

                if name == "openclaw_chat":
                    logger.info(f"[chat/action] 调用 OpenClaw 助手: {args}")
                    return _sync_call_openclaw_chat(args)

                if name == "claude_code":
                    logger.info(f"[chat/action] 调用 Claude Code: {args}")
                    result = _sync_call_claude_code(args)
                    if sub_event_handler:
                        _extract_claude_code_sub_events(result, sub_event_handler)
                    return result

                if name == "sub_agent":
                    logger.info(f"[chat/action] 调用子 Agent: {args}")
                    # 传递 sub_event_handler 实现流式事件透传
                    # 子 Agent 内部的思考/回复/工具调用会通过 event_callback 实时推送
                    result = _sync_call_sub_agent(args, sub_event_handler=sub_event_handler)
                    # 流式事件已透传，这里只在无 sub_event_handler 时推送汇总
                    if not sub_event_handler and isinstance(result, dict):
                        if result.get("reply"):
                            logger.info(
                                f"[chat/action] 子 Agent 完成: steps={result.get('steps', 0)}, "
                                f"elapsed={result.get('elapsed', 0):.1f}s, "
                                f"model={result.get('model', 'unknown')}"
                            )
                    return result

                if name == "execute_action":
                    logger.info(f"[chat/action] 调用 execute_action: {args}")
                    result = _sync_call_mcp_tool(name, args)
                    if sub_event_handler:
                        _extract_execute_action_sub_events(result, sub_event_handler)
                    return result

                logger.info(f"[chat/action] 调用工具: {name}({args})")
                return _sync_call_mcp_tool(name, args)

            # 先保存用户消息，确保即使流中断也能在历史中查到
            user_saved = False
            try:
                save_message(
                    device_id=device_id,
                    role="user",
                    content=req.message,
                    images=req.images,
                )
                user_saved = True
            except Exception as e:
                logger.error(f"[chat/action] 保存用户消息失败: {type(e).__name__}: {e}")

            # 调用 LLM 工具调用循环
            sync_gen = client.chat_with_tools_iter(
                messages=messages,
                tools=tools,
                tool_executor=tool_executor,
                max_steps=req.max_steps,
            )

            final_reply = ""
            thinking_text = ""
            tools_used: List[Dict[str, Any]] = []
            timeline_events: List[Dict[str, Any]] = []  # 按时间顺序的事件流（thinking/tool/reply 交错）
            current_tool_args: Dict[str, Any] = {}
            current_tool_name: str = ""
            current_thinking_text = ""  # 当前正在进行的思考（用于 timeline）
            assistant_saved = False

            def _append_sub_event(parent_tool: str, sub_event: Dict[str, Any]) -> None:
                """将子事件挂到对应父工具块的 sub_timeline 中。"""
                for i in range(len(timeline_events) - 1, -1, -1):
                    ev = timeline_events[i]
                    if ev.get("type") == "tool" and ev.get("name") == parent_tool:
                        if "sub_timeline" not in ev:
                            ev["sub_timeline"] = []
                        ev["sub_timeline"].append(sub_event)
                        break

            try:
                # 初始化可视化事件总线（确保主 Agent 节点存在）
                try:
                    from visualization.event_bus import visualization_bus
                    visualization_bus.ensure_main_agent()
                except Exception as e:
                    logger.warning(f"[chat/action] 可视化总线初始化失败: {e}")

                async for event in _to_async_iter(sync_gen):
                    etype = event.get("type")
                    if etype == "thinking_chunk":
                        yield _sse({"thinking_chunk": event["content"]})
                        # 累积当前思考片段（用于 timeline 记录）
                        current_thinking_text += event["content"]
                        # 推送到可视化总线
                        try:
                            visualization_bus.emit_event({
                                "type": "thinking_chunk",
                                "content": event["content"],
                            })
                        except Exception as _e:
                            logger.warning(f"[chat/action] 可视化推送 thinking_chunk 失败: {type(_e).__name__}: {_e}")
                    elif etype == "reply_chunk":
                        yield _sse({"reply_chunk": event["content"]})
                        # 推送到可视化总线
                        try:
                            visualization_bus.emit_event({
                                "type": "reply_chunk",
                                "content": event["content"],
                            })
                        except Exception as _e:
                            logger.warning(f"[chat/action] 可视化推送 reply_chunk 失败: {type(_e).__name__}: {_e}")
                    elif etype == "thinking":
                        thinking_text = event["content"]
                        yield _sse({"thinking": thinking_text})
                        # 一轮思考结束：追加到 timeline
                        if thinking_text.strip():
                            timeline_events.append({
                                "type": "thinking",
                                "content": thinking_text,
                            })
                        current_thinking_text = ""
                    elif etype == "tool_start":
                        current_tool_name = event["name"]
                        current_tool_args = event.get("args", {})
                        yield _sse({"tool_calling": event["name"], "args": current_tool_args})
                        # 如果有未结束的思考片段，先追加到 timeline
                        if current_thinking_text.strip():
                            timeline_events.append({
                                "type": "thinking",
                                "content": current_thinking_text,
                            })
                            current_thinking_text = ""
                        # 工具开始：追加到 timeline（result 待 tool_result 时回填）
                        timeline_events.append({
                            "type": "tool",
                            "name": event["name"],
                            "args": current_tool_args,
                            "result": None,
                        })
                        # 推送到可视化总线
                        try:
                            visualization_bus.emit_event({
                                "type": "tool_start",
                                "name": event["name"],
                                "args": current_tool_args,
                            })
                        except Exception as _e:
                            logger.warning(f"[chat/action] 可视化推送 tool_start 失败: {type(_e).__name__}: {_e}")
                    elif etype == "sub_event":
                        parent_tool = event.get("parent_tool", current_tool_name)
                        sub_event = event.get("event", {})
                        if sub_event:
                            yield _sse({"sub_event": sub_event, "parent_tool": parent_tool})
                            _append_sub_event(parent_tool, sub_event)
                            # 推送到可视化总线
                            try:
                                visualization_bus.emit_event({
                                    "type": "sub_event",
                                    "parent_tool": parent_tool,
                                    "event": sub_event,
                                })
                            except Exception as _e:
                                logger.warning(f"[chat/action] 可视化推送 sub_event 失败: {type(_e).__name__}: {_e}")
                    elif etype == "tool_result":
                        tools_used.append({
                            "name": event["name"],
                            "args": current_tool_args,
                            "result": event["result"],
                        })
                        yield _sse({"tool_result": event["result"], "tool_name": event["name"]})
                        # 回填最后一个 tool 事件的 result
                        for i in range(len(timeline_events) - 1, -1, -1):
                            ev = timeline_events[i]
                            if ev["type"] == "tool" and ev["name"] == event["name"] and ev.get("result") is None:
                                ev["result"] = event["result"]
                                break
                        # 推送到可视化总线
                        try:
                            visualization_bus.emit_event({
                                "type": "tool_result",
                                "name": event["name"],
                                "result": event["result"],
                            })
                        except Exception as _e:
                            logger.warning(f"[chat/action] 可视化推送 tool_result 失败: {type(_e).__name__}: {_e}")
                    elif etype == "reply":
                        final_reply = event["content"]
                        yield _sse({"reply": final_reply})
                        # 最终回复：追加到 timeline
                        if final_reply.strip():
                            timeline_events.append({
                                "type": "reply",
                                "content": final_reply,
                            })
                    elif etype == "done":
                        yield _sse({"done": True, "actions": event.get("actions", [])})
                        # 推送到可视化总线
                        try:
                            visualization_bus.emit_event({"type": "done"})
                        except Exception as _e:
                            logger.warning(f"[chat/action] 可视化推送 done 失败: {type(_e).__name__}: {_e}")
                    elif etype == "error":
                        yield _sse({"error": event.get("message", "未知错误")})
            finally:
                # 兜底保存助手回复（无论流是否正常结束）
                if user_saved and final_reply and not assistant_saved:
                    try:
                        save_message(
                            device_id=device_id,
                            role="assistant",
                            content=final_reply,
                            thinking=thinking_text,
                            tool_calls=tools_used,
                            timeline=timeline_events,
                        )
                        assistant_saved = True
                        logger.info(
                            f"[chat/action] 保存助手消息: device={device_id}, "
                            f"reply={len(final_reply)}字, thinking={len(thinking_text)}字, "
                            f"tools={len(tools_used)}, timeline={len(timeline_events)}"
                        )
                    except Exception as e:
                        logger.error(f"[chat/action] 保存助手回复失败: {type(e).__name__}: {e}")

                # 异步提取记忆（后台线程，不阻塞响应）
                if final_reply:
                    try:
                        from memory.extractor import extract_and_store_async
                        extract_and_store_async(req.message, final_reply, thinking_text)
                    except Exception as e:
                        logger.warning(f"[chat/action] 记忆提取启动失败: {type(e).__name__}: {e}")

            logger.info(
                f"[chat/action] 完成: device={device_id}, "
                f"回复长度={len(final_reply)}"
            )

        except Exception as e:
            logger.error(f"[chat/action] 失败: {type(e).__name__}: {e}")
            yield _sse({"error": f"{type(e).__name__}: {str(e)[:200]}"})
        finally:
            # 无论成功或失败，都清除对话活跃状态
            set_chat_active(device_id, False, "chat_action")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/clear")
async def chat_clear(request: Request):
    """清空指定设备的对话历史。"""
    device_id = _get_device_id(request)
    deleted = clear_history(device_id)
    logger.info(f"[chat/clear] 清空: device={device_id}, deleted={deleted}")
    return {"deleted": deleted, "message": "对话历史已清空"}


@router.get("/history")
async def chat_history(request: Request, limit: int = 50, offset: int = 0):
    """获取对话历史（按时间倒序）。"""
    device_id = _get_device_id(request)
    messages = get_history(device_id, limit=limit, offset=offset)
    return {
        "device_id": device_id,
        "count": len(messages),
        "messages": messages,
    }


@router.get("/context")
async def chat_context(request: Request):
    """获取当前 LLM 上下文信息：长度、占用率、压缩率等。"""
    device_id = _get_device_id(request)
    try:
        system_prompt = get_system_prompt()
        info = get_context_info(device_id, system_prompt)
        # 附加 token usage 信息
        try:
            client = get_llm_client()
            usage = client.get_last_token_usage()
            info["real_prompt_tokens"] = usage["prompt_tokens"]
            info["real_completion_tokens"] = usage["completion_tokens"]
            info["real_total_tokens"] = usage["total_tokens"]
            info["token_source"] = "lmstudio" if usage["total_tokens"] > 0 else "estimate"
        except Exception as e:
            logger.warning(f"[chat/context] 获取 token usage 失败: {e}")
            info["token_source"] = "estimate"
        return info
    except Exception as e:
        logger.error(f"[chat/context] 失败: {type(e).__name__}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"获取上下文失败: {type(e).__name__}: {str(e)[:200]}",
        )
