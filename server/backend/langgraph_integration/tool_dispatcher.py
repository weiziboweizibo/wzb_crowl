"""统一工具调度器

将服务器端工具（load_skill / web_search / deep_search / claude_code 等）
和客户端 MCP 工具（screenshot / execute_action / read_file 等）统一封装为
LangChain Tool 对象，供 LangGraph 工作流调用。

工具调用路径：
  - 服务器端工具 → 直接调用对应模块函数
  - 客户端 MCP 工具 → 通过 mcp_proxy WebSocket 转发到客户端执行

路径基于 __file__ 计算，迁移友好。
"""
import asyncio
import json
import traceback
from typing import Any, Dict, List, Optional, Callable

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, create_model
from safety import get_logger

logger = get_logger("langgraph.tool_dispatcher")

# 延迟导入 MCP 工具 schema（避免循环依赖）
_mcp_schemas_cache: Optional[List[Dict]] = None


def _get_mcp_tool_schemas() -> List[Dict[str, Any]]:
    """获取所有 MCP 工具 schema（带缓存）"""
    global _mcp_schemas_cache
    if _mcp_schemas_cache is not None:
        return _mcp_schemas_cache
    try:
        from mcp_proxy.router import MCP_TOOL_SCHEMAS
        _mcp_schemas_cache = MCP_TOOL_SCHEMAS
        return _mcp_schemas_cache
    except Exception as e:
        logger.error(f"[tool_dispatcher] 加载 MCP_TOOL_SCHEMAS 失败: {e}")
        return []


def _get_default_device_id() -> str:
    """获取默认设备 ID（第一个已连接的客户端）"""
    try:
        from mcp_proxy.websocket_manager import get_connection_manager
        manager = get_connection_manager()
        devices = manager.get_connected_devices()
        if devices:
            return list(devices)[0]
    except Exception as e:
        logger.warning(f"[tool_dispatcher] 获取设备列表失败: {e}")
    return "default-device"


# ============================================
# 服务器端工具实现
# ============================================

async def _call_load_skill(args: Dict[str, Any]) -> Dict[str, Any]:
    """加载技能文件"""
    from prompts.system_prompt import load_skill
    skill_name = args.get("name", "")
    content = load_skill(skill_name)
    if content:
        logger.info(f"[tool_dispatcher] load_skill: {skill_name} ({len(content)} 字)")
        return {"status": "loaded", "skill": skill_name, "content": content}
    return {"error": f"技能 '{skill_name}' 不存在"}


async def _call_web_search(args: Dict[str, Any]) -> Dict[str, Any]:
    """联网搜索（服务器本地 SearXNG）

    使用 search.searxng_client.SearXNGClient 进行搜索，与 chat/router.py 的
    _sync_call_web_search 实现保持一致。
    """
    try:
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

        engines_str = _coerce_str(args.get("engines", ""), "")
        engines_list = None
        if engines_str:
            engines_list = [e.strip() for e in engines_str.split(",") if e.strip()]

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
            logger.warning(f"[tool_dispatcher] web_search 失败: {result['error']}")
            return {"error": result["error"], "query": query}

        logger.info(
            f"[tool_dispatcher] web_search 完成: query='{query}', "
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
        logger.error(f"[tool_dispatcher] web_search 失败: {e}", exc_info=True)
        return {"error": f"web_search 失败: {type(e).__name__}: {e}"}


async def _call_deep_search(args: Dict[str, Any],
                            sub_event_handler: Optional[Callable] = None) -> Dict[str, Any]:
    """深度搜索（多轮搜索 + 报告生成）

    Args:
        args: 工具参数
        sub_event_handler: 可选子事件回调，用于向父级 Agent 透传搜索过程中的
            thinking / tool_start / tool_result / reply 事件
    """
    try:
        from search.deep_search import get_deep_search_orchestrator
        query = args.get("query", "")
        if not query:
            return {"error": "搜索查询不能为空"}
        language = args.get("language", "zh-CN") or "zh-CN"
        max_rounds = args.get("max_rounds", 8) or 8
        results_per_search = args.get("results_per_search", 32) or 32

        orchestrator = get_deep_search_orchestrator()
        # deep_search 是同步方法，需要在线程中执行
        result = await asyncio.to_thread(
            orchestrator.deep_search,
            query=query,
            language=language,
            max_rounds=max_rounds,
            results_per_search=results_per_search,
            event_callback=sub_event_handler,
        )
        return result
    except Exception as e:
        logger.error(f"[tool_dispatcher] deep_search 失败: {e}", exc_info=True)
        return {"error": f"deep_search 失败: {type(e).__name__}: {e}"}


async def _call_create_task(args: Dict[str, Any]) -> Dict[str, Any]:
    """创建定时任务"""
    try:
        from tasks.task_scheduler import get_task_scheduler
        scheduler = get_task_scheduler()
        result = await asyncio.to_thread(scheduler.create_task, args)
        return result
    except Exception as e:
        logger.error(f"[tool_dispatcher] create_task 失败: {e}", exc_info=True)
        return {"error": f"create_task 失败: {type(e).__name__}: {e}"}


async def _call_list_tasks(args: Dict[str, Any]) -> Dict[str, Any]:
    """查看任务列表"""
    try:
        from tasks.task_scheduler import get_task_scheduler
        scheduler = get_task_scheduler()
        result = await asyncio.to_thread(scheduler.list_tasks)
        return {"tasks": result}
    except Exception as e:
        return {"error": f"list_tasks 失败: {type(e).__name__}: {e}"}


async def _call_cancel_task(args: Dict[str, Any]) -> Dict[str, Any]:
    """取消定时任务"""
    try:
        from tasks.task_scheduler import get_task_scheduler
        scheduler = get_task_scheduler()
        task_id = args.get("task_id", "")
        result = await asyncio.to_thread(scheduler.cancel_task, task_id)
        return result
    except Exception as e:
        return {"error": f"cancel_task 失败: {type(e).__name__}: {e}"}


async def _call_claude_code(args: Dict[str, Any], device_id: Optional[str] = None) -> Dict[str, Any]:
    """调用 Claude Code（cc-haha 封装）

    服务器端翻译层：将统一的 claude_code 工具调用翻译为客户端的
    claude_create_session（新建会话）或 claude_send_message（续接会话），
    通过 WebSocket 转发到桌面客户端执行。

    包含模型调度逻辑：调用前切换到 Claude Code 专用模型，调用后恢复主模型。

    Args:
        args: 工具参数，包含 project_path / message / session_id
        device_id: 客户端设备 ID
    """
    import config as cfg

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

    # ---- 模型调度：切换到 Claude Code 专用模型 ----
    model_switched = False
    claude_model = getattr(cfg, "CLAUDE_CODE_MODEL", "qwythos")
    try:
        from model_manager import model_manager
        if claude_model and claude_model != cfg.DEFAULT_MODEL:
            logger.info(f"[tool_dispatcher] Claude Code 模型调度: 切换到 {claude_model}")
            switch_result = await asyncio.to_thread(
                model_manager.switch_to_model, claude_model, "claude_code"
            )
            model_switched = switch_result.get("success", False)
            if not model_switched:
                error_msg = (
                    f"Claude Code 专用模型 {claude_model} 切换失败: "
                    f"{switch_result.get('error', '未知错误')}。"
                )
                logger.error(f"[tool_dispatcher] {error_msg}")
                return {"error": error_msg}
            logger.info(f"[tool_dispatcher] 模型切换完成: {claude_model}")
        else:
            if not model_manager.is_running:
                return {
                    "error": f"Claude Code 模型 {claude_model} 与主模型相同，但当前没有模型在运行。"
                }
            model_switched = True
    except Exception as e:
        logger.error(f"[tool_dispatcher] Claude Code 模型调度异常: {type(e).__name__}: {e}")
        return {"error": f"模型调度异常: {type(e).__name__}: {str(e)[:200]}"}

    # ---- 通过 WebSocket 调用客户端 cc-haha ----
    try:
        if session_id:
            # 续接已有会话 → claude_send_message
            logger.info(
                f"[tool_dispatcher] Claude Code 续接会话: "
                f"project={project_path}, session={session_id}, "
                f"message_len={len(message)}"
            )
            translated_args = {
                "session_id": session_id,
                "message": message,
                "project_path": project_path,
            }
            result = await _call_mcp_tool_via_ws(
                "claude_send_message", translated_args, device_id
            )
        else:
            # 创建新会话 → claude_create_session
            logger.info(
                f"[tool_dispatcher] Claude Code 创建新会话: "
                f"project={project_path}, message_len={len(message)}"
            )
            translated_args = {
                "project_path": project_path,
                "first_message": message,
            }
            result = await _call_mcp_tool_via_ws(
                "claude_create_session", translated_args, device_id
            )
    finally:
        # ---- 模型调度：恢复主模型 ----
        if model_switched:
            try:
                from model_manager import model_manager
                logger.info(
                    f"[tool_dispatcher] Claude Code 模型调度: 恢复主模型 {cfg.DEFAULT_MODEL}"
                )
                await asyncio.to_thread(
                    model_manager.restore_default_model, "claude_code_done"
                )
            except Exception as e:
                logger.error(f"[tool_dispatcher] 恢复主模型失败: {type(e).__name__}: {e}")

    logger.info(
        f"[tool_dispatcher] Claude Code 调用完成: "
        f"session_id={result.get('session_id', '未知') if isinstance(result, dict) else '未知'}"
    )
    return result


async def _call_openclaw_chat(args: Dict[str, Any]) -> Dict[str, Any]:
    """调用 OpenClaw 助手（通过 OpenClawBridge 单例）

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
        f"[tool_dispatcher] 调用 OpenClaw: message_len={len(message)}, "
        f"session_id={session_id or '无'}"
    )

    try:
        from openclaw.bridge import get_bridge
        bridge = get_bridge()
        result = await bridge.chat(message, session_id=session_id)

        if result.ok:
            logger.info(
                f"[tool_dispatcher] OpenClaw 调用成功: "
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
            logger.warning(f"[tool_dispatcher] OpenClaw 调用失败: {result.error[:200]}")
            return {
                "ok": False,
                "error": result.error or "OpenClaw 调用失败（未知错误）",
                "elapsed_ms": result.elapsed_ms,
            }
    except Exception as e:
        logger.error(f"[tool_dispatcher] OpenClaw 调用异常: {type(e).__name__}: {e}")
        return {"error": f"OpenClaw 调用异常: {type(e).__name__}: {str(e)[:200]}"}


async def _call_sub_agent(args: Dict[str, Any], device_id: Optional[str] = None) -> Dict[str, Any]:
    """启动子 Agent 执行独立任务

    子 Agent 特性：
      - 系统提示词 = 父 Agent 提供 + SKILL.md（自动注入）+ 可用技能列表
      - 可调用所有工具（包括 sub_agent 自身，支持递归，最大深度 3）
      - 与主 Agent 共享长期记忆系统（同一 device_id）
      - 模型由父 Agent 定义（默认 qwen3.6，可选 /root/models/ 中除 UI-TARS 外的任何模型）
      - 子 Agent 的回复不会显示给用户，只返回给父 Agent

    Args:
        args: 工具参数（task / system_prompt / model / max_steps / list_models_only）
        device_id: 客户端设备 ID

    Returns:
        {"reply": str, "steps": int, "elapsed": float, "model": str}
        或 {"models": [...]}（list_models_only=true 时）
        或 {"error": str}
    """
    try:
        from sub_agent.runner import run_sub_agent as _run
        return await _run(args, device_id)
    except Exception as e:
        logger.error(f"[tool_dispatcher] sub_agent 调用异常: {type(e).__name__}: {e}", exc_info=True)
        return {"error": f"sub_agent 调用异常: {type(e).__name__}: {str(e)[:500]}"}


# ============================================
# 客户端 MCP 工具调用（通过 WebSocket）
# ============================================

async def _call_mcp_tool_via_ws(tool_name: str, args: Dict[str, Any],
                                 device_id: Optional[str] = None) -> Dict[str, Any]:
    """通过 WebSocket 调用客户端 MCP 工具"""
    from mcp_proxy.websocket_manager import get_connection_manager

    if device_id is None:
        device_id = _get_default_device_id()

    manager = get_connection_manager()
    if not manager.is_connected(device_id):
        connected = manager.get_connected_devices()
        logger.warning(
            f"[tool_dispatcher] 设备 {device_id} 未连接，无法调用 {tool_name}；"
            f"已连接: {list(connected) if connected else '无'}"
        )
        return {
            "error": f"桌面客户端未连接（设备 {device_id}），无法执行工具 {tool_name}",
            "connected_devices": list(connected) if connected else [],
        }

    # 根据工具类型设置超时
    timeout = 120
    if tool_name == "execute_action":
        timeout = 600
    elif tool_name.startswith("claude_"):
        timeout = 600
    elif tool_name == "office_cli":
        timeout = 200
    elif tool_name == "parse_document":
        timeout = 300

    try:
        result = await manager.call_tool(device_id, tool_name, args, timeout=timeout)
        return result
    except Exception as e:
        logger.error(
            f"[tool_dispatcher] MCP 工具调用失败: {tool_name}: "
            f"{type(e).__name__}: {e}"
        )
        return {"error": f"{type(e).__name__}: {str(e)}"}


# ============================================
# 统一工具调度
# ============================================

# 服务器端工具映射（无需通过 WebSocket 调用客户端）
_SERVER_SIDE_TOOLS: Dict[str, Callable] = {
    "load_skill": _call_load_skill,
    "web_search": _call_web_search,
    "deep_search": _call_deep_search,
    "create_task": _call_create_task,
    "list_tasks": _call_list_tasks,
    "cancel_task": _call_cancel_task,
    "claude_code": _call_claude_code,
    "openclaw_chat": _call_openclaw_chat,
    "sub_agent": _call_sub_agent,
}

# 工具名别名映射（与 chat/router.py 的 normalize_tool_name 保持一致）
_TOOL_NAME_ALIASES: Dict[str, str] = {
    "claude_create_session": "claude_code",
    "claude_send_message": "claude_code",
    "web-search": "web_search",
    "deep-search": "deep_search",
    "search": "web_search",
    "claude": "claude_code",
}


def _normalize_tool_name(name: str) -> str:
    """规范化工具名（别名映射 + 小写）"""
    if not name:
        return name
    lower = name.lower().strip()
    return _TOOL_NAME_ALIASES.get(lower, lower)


async def dispatch_tool(name: str, args: Dict[str, Any],
                        device_id: Optional[str] = None,
                        sub_event_handler: Optional[Callable] = None) -> Dict[str, Any]:
    """统一工具调度入口

    Args:
        name: 工具名（支持别名）
        args: 工具参数
        device_id: 客户端设备 ID（MCP 工具需要，服务器端工具忽略）
        sub_event_handler: 可选子事件回调，用于复杂工具（deep_search 等）
            向父级 Agent 透传内部子事件流

    Returns:
        工具执行结果字典
    """
    normalized = _normalize_tool_name(name)
    if normalized != name:
        logger.info(f"[tool_dispatcher] 工具名规范化: {name!r} → {normalized!r}")

    # 服务器端工具：直接调用
    if normalized in _SERVER_SIDE_TOOLS:
        handler = _SERVER_SIDE_TOOLS[normalized]
        try:
            # 复杂工具透传 sub_event_handler（优先尝试关键字参数，兼容旧签名）
            if normalized == "deep_search" and sub_event_handler is not None:
                return await handler(args, sub_event_handler=sub_event_handler)
            # claude_code 和 sub_agent 需要 device_id 参数
            if normalized in ("claude_code", "sub_agent"):
                return await handler(args, device_id)
            return await handler(args)
        except Exception as e:
            logger.error(
                f"[tool_dispatcher] 服务器端工具 {normalized} 异常: "
                f"{type(e).__name__}: {e}",
                exc_info=True,
            )
            return {"error": f"{type(e).__name__}: {str(e)}"}

    # 客户端 MCP 工具：通过 WebSocket 转发
    return await _call_mcp_tool_via_ws(normalized, args, device_id)


# ============================================
# LangChain Tool 对象生成
# ============================================

# 服务器端工具 schema（OpenAI function 格式）
_SERVER_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "load_skill",
            "description": "加载技能的详细说明。传入技能名（不含.md后缀），返回技能的完整操作规则。",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "技能名称"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "联网搜索（SearXNG）。用短关键词搜索，返回多条结果摘要。适合简单实时查询。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "max_results": {"type": "integer", "description": "最大结果数", "default": 10},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "deep_search",
            "description": "深度搜索（多轮搜索+报告生成）。适合复杂研究、规格对比、深度分析。耗时30-120秒。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索查询（自然语言）"},
                    "max_rounds": {"type": "integer", "description": "最大搜索轮次", "default": 8},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "创建定时任务（提醒）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "任务标题"},
                    "message": {"type": "string", "description": "任务内容/提醒消息"},
                    "execute_at": {"type": "string", "description": "执行时间（ISO格式）"},
                },
                "required": ["title", "message", "execute_at"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "查看当前所有定时任务列表。",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_task",
            "description": "取消指定的定时任务。",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "description": "任务ID"},
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "claude_code",
            "description": "调用 Claude Code 进行编程任务（创建会话或发送消息）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "发送给 Claude Code 的消息"},
                    "session_id": {"type": "string", "description": "已有会话ID（可选）"},
                    "project_path": {"type": "string", "description": "项目路径（可选）"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "sub_agent",
            "description": (
                "启动子 Agent 执行独立任务。子 Agent 拥有与主 Agent 相同的工具集"
                "（包括 sub_agent 自身，支持递归），共享长期记忆系统。"
                "适用于复杂多步骤任务、需要独立上下文的子任务。"
                "首次使用建议先调用 list_models_only=true 查看可用模型。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {"type": "string", "description": "子 Agent 要执行的任务内容"},
                    "system_prompt": {"type": "string", "description": "子 Agent 的系统提示词（SKILL.md 会自动追加）"},
                    "model": {"type": "string", "description": "模型名（默认 qwen3.6）", "default": "qwen3.6"},
                    "max_steps": {"type": "integer", "description": "最大工具调用轮次", "default": 30},
                    "list_models_only": {"type": "boolean", "description": "仅列出可用模型", "default": False},
                },
                "required": ["task", "system_prompt"],
            },
        },
    },
]


def _schema_to_pydantic_model(schema: Dict[str, Any], model_name: str) -> type:
    """将 JSON Schema properties 转换为 Pydantic 模型"""
    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    fields = {}
    for prop_name, prop_schema in properties.items():
        prop_type = prop_schema.get("type", "string")
        py_type_map = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        py_type = py_type_map.get(prop_type, str)
        if prop_name in required:
            fields[prop_name] = (py_type, ...)
        else:
            fields[prop_name] = (py_type, None)
    return create_model(model_name, **fields)


def _make_tool_from_schema(tool_schema: Dict[str, Any],
                           device_id_getter: Callable[[], str]) -> StructuredTool:
    """从 OpenAI function schema 创建 LangChain StructuredTool

    同时提供同步和异步实现，确保兼容 graph.invoke 和 graph.ainvoke。
    同步实现通过 asyncio.run 在子线程中执行异步函数。
    """
    func_def = tool_schema["function"]
    name = func_def["name"]
    description = func_def.get("description", "")
    params_schema = func_def.get("parameters", {"type": "object", "properties": {}})

    args_model = _schema_to_pydantic_model(params_schema, f"{name}_args")

    async def _async_call(**kwargs) -> str:
        device_id = device_id_getter()
        result = await dispatch_tool(name, kwargs, device_id)
        # 将结果转为字符串（LLM 需要文本输入）
        try:
            return json.dumps(result, ensure_ascii=False, default=str)[:8000]
        except Exception:
            return str(result)[:8000]

    def _sync_call(**kwargs) -> str:
        """同步包装：在子线程中通过 asyncio.run 执行异步函数

        graph.invoke 在 asyncio.to_thread 中运行（在子线程），
        所以这里可以安全地创建新的事件循环。
        """
        try:
            # 尝试获取当前事件循环
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 如果在事件循环中，使用 run_coroutine_threadsafe
                import concurrent.futures
                future = asyncio.run_coroutine_threadsafe(_async_call(**kwargs), loop)
                return future.result(timeout=300)
            else:
                # 没有运行中的事件循环，直接 run
                return asyncio.run(_async_call(**kwargs))
        except RuntimeError:
            # 没有事件循环，创建新的
            return asyncio.run(_async_call(**kwargs))

    return StructuredTool.from_function(
        func=_sync_call,
        coroutine=_async_call,
        name=name,
        description=description,
        args_schema=args_model,
    )


def get_all_langchain_tools(device_id_getter: Optional[Callable[[], str]] = None) -> List[StructuredTool]:
    """获取所有可用的 LangChain 工具（服务器端 + 客户端 MCP）

    Args:
        device_id_getter: 获取当前设备 ID 的回调函数（默认用 _get_default_device_id）

    Returns:
        LangChain StructuredTool 列表
    """
    if device_id_getter is None:
        device_id_getter = _get_default_device_id

    tools: List[StructuredTool] = []

    # 1. 服务器端工具
    for schema in _SERVER_TOOL_SCHEMAS:
        try:
            tool = _make_tool_from_schema(schema, device_id_getter)
            tools.append(tool)
        except Exception as e:
            logger.warning(f"[tool_dispatcher] 创建服务器工具 {schema['function']['name']} 失败: {e}")

    # 2. 客户端 MCP 工具
    mcp_schemas = _get_mcp_tool_schemas()
    for schema in mcp_schemas:
        tool_name = schema.get("function", {}).get("name", "")
        # 跳过已作为服务器端工具处理的（避免重复）
        if tool_name in _SERVER_SIDE_TOOLS:
            continue
        try:
            tool = _make_tool_from_schema(schema, device_id_getter)
            tools.append(tool)
        except Exception as e:
            logger.warning(f"[tool_dispatcher] 创建 MCP 工具 {tool_name} 失败: {e}")

    logger.info(f"[tool_dispatcher] 已生成 {len(tools)} 个 LangChain 工具")
    return tools


def list_all_tool_names() -> List[str]:
    """列出所有工具名（服务器端 + MCP）"""
    names = [s["function"]["name"] for s in _SERVER_TOOL_SCHEMAS]
    mcp_names = [s.get("function", {}).get("name", "") for s in _get_mcp_tool_schemas()]
    # 去重（服务器端工具优先）
    seen = set(names)
    for n in mcp_names:
        if n and n not in seen:
            names.append(n)
            seen.add(n)
    return names
