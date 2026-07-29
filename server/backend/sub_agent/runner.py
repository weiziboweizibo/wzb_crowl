"""子 Agent 运行器

功能：
  1. list_available_models(): 扫描 /root/models/ 目录，列出可用模型（排除 UI-TARS）
  2. run_sub_agent(): 启动子 Agent 执行任务
  3. sync_run_sub_agent(): 同步包装器，供 tool_executor 调用

子 Agent 特性：
  - 系统提示词 = 父 Agent 提供的 system_prompt + SKILL.md（自动注入）+ 可用技能列表
  - 可调用所有工具（包括 sub_agent 自身，支持递归）
  - 与主 Agent 共享长期记忆系统（同一 device_id、同一向量存储）
  - 模型由父 Agent 定义（默认 qwen3.6，可选 /root/models/ 中除 UI-TARS 外的任何模型）
  - 工具仅在子 Agent 完成工作后返回最终回复

技术要点：
  - 模型切换：保存当前模型 → 切换到目标模型 → 运行 → 恢复原模型（支持递归嵌套）
  - 工具调度：通过 asyncio.run_coroutine_threadsafe 在主事件循环上执行异步工具调用
  - 上下文隔离：子 Agent 使用独立的 messages 数组，不污染主对话历史
  - 记忆共享：子 Agent 可读取最近对话历史作为上下文，使用相同的 device_id 调用 MCP 工具
"""
import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from safety import get_logger

logger = get_logger("sub_agent")

# SKILL.md 路径（项目根目录）
_SKILL_MD_PATH = Path(__file__).resolve().parent.parent.parent.parent / "legacy" / "SKILL.md"

# /root/models/ 目录
_MODELS_DIR = Path("/root/models")

# 子 Agent 最大工具调用轮次（防止无限循环）
_DEFAULT_MAX_STEPS = 30
# 子 Agent 整体超时（秒）
_SUB_AGENT_TIMEOUT = 600

# 排除的模型目录名（UI-TARS 是视觉操作模型，不适合文本对话）
_EXCLUDED_MODEL_DIRS = {"UI-TARS"}


# ============================================
# 工具 Schema 定义
# ============================================
SUB_AGENT_TOOL_SCHEMA: Dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "sub_agent",
        "description": (
            "启动一个子 Agent 执行独立任务。子 Agent 拥有与主 Agent 相同的工具集"
            "（包括 sub_agent 自身，支持递归），共享长期记忆系统。"
            "适用于：复杂多步骤任务、需要独立上下文的子任务、并行处理不同子任务等。"
            "注意：子 Agent 的回复不会显示给用户，只会返回给父 Agent。"
            "首次使用时建议先调用 list_models_only=true 查看可用模型。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "子 Agent 要执行的任务内容（详细描述，子 Agent 据此独立工作）",
                },
                "system_prompt": {
                    "type": "string",
                    "description": (
                        "子 Agent 的系统提示词，定义子 Agent 的角色、行为规范、输出格式等。"
                        "工具会自动追加 SKILL.md 技能调用规则和可用技能列表，无需手动写入。"
                    ),
                },
                "model": {
                    "type": "string",
                    "description": (
                        "子 Agent 使用的模型名（默认 qwen3.6）。"
                        "可用模型请用 list_models_only=true 查询。"
                        "可选择 /root/models/ 中除 UI-TARS 外的任何模型。"
                    ),
                    "default": "qwen3.6",
                },
                "max_steps": {
                    "type": "integer",
                    "description": "子 Agent 最大工具调用轮次（默认 30，防止无限循环）",
                    "default": 30,
                },
                "enable_thinking": {
                    "type": "boolean",
                    "description": (
                        "是否启用思考模式（默认 false）。"
                        "禁用思考模式可加速响应（简单任务 ~10s vs ~90s）。"
                        "仅在任务需要复杂推理时启用。"
                    ),
                    "default": False,
                },
                "list_models_only": {
                    "type": "boolean",
                    "description": "仅列出可用模型列表，不启动子 Agent（默认 false）",
                    "default": False,
                },
            },
            "required": ["task", "system_prompt"],
        },
    },
}


# ============================================
# 模型列表
# ============================================
def list_available_models() -> List[Dict[str, str]]:
    """扫描 /root/models/ 目录和 config.MODELS，列出可用模型（排除 UI-TARS）。

    Returns:
        [{"name": "qwen3.6", "display_name": "...", "description": "...",
          "in_config": True, "dir_exists": True, "gguf_files": ["..."]}, ...]
    """
    result: List[Dict[str, str]] = []

    # 1. 从 config.MODELS 获取已配置的模型
    try:
        import config as cfg
        configured_models = dict(cfg.MODELS)
    except Exception as e:
        logger.warning(f"[sub_agent] 加载 config.MODELS 失败: {e}")
        configured_models = {}

    # 2. 扫描 /root/models/ 目录
    dir_models: Dict[str, List[str]] = {}
    try:
        if _MODELS_DIR.exists():
            for subdir in sorted(_MODELS_DIR.iterdir()):
                if not subdir.is_dir():
                    continue
                dir_name = subdir.name
                if dir_name in _EXCLUDED_MODEL_DIRS:
                    continue
                # 查找 .gguf 文件
                gguf_files = sorted([f.name for f in subdir.glob("*.gguf") if f.is_file()])
                if gguf_files:
                    dir_models[dir_name] = gguf_files
    except Exception as e:
        logger.warning(f"[sub_agent] 扫描 /root/models/ 失败: {e}")

    # 3. 合并：已配置的模型 + 目录中发现的模型
    seen_names = set()

    # 先添加已配置的模型（排除 ui-tars）
    for model_key, mcfg in configured_models.items():
        if model_key in _EXCLUDED_MODEL_DIRS or model_key.lower() in _EXCLUDED_MODEL_DIRS:
            continue
        if mcfg.get("role") == "vision":  # 排除视觉模型
            continue
        dir_name = model_key
        gguf_files = dir_models.get(dir_name, [])
        result.append({
            "name": model_key,
            "display_name": mcfg.get("display_name", model_key),
            "description": mcfg.get("description", ""),
            "in_config": True,
            "dir_exists": dir_name in dir_models,
            "gguf_files": gguf_files,
            "context_length": mcfg.get("context_length", 32768),
            "enable_thinking": mcfg.get("enable_thinking", False),
        })
        seen_names.add(dir_name.lower())

    # 再添加目录中发现但未配置的模型
    for dir_name, gguf_files in dir_models.items():
        if dir_name.lower() in seen_names:
            continue
        result.append({
            "name": dir_name,
            "display_name": dir_name,
            "description": "未在 config.py 中配置（使用默认参数加载）",
            "in_config": False,
            "dir_exists": True,
            "gguf_files": gguf_files,
            "context_length": 32768,
            "enable_thinking": False,
        })

    logger.info(f"[sub_agent] 列出可用模型: {len(result)} 个")
    return result


# ============================================
# 系统提示词构建
# ============================================
def _load_skill_md() -> str:
    """加载 SKILL.md 内容（技能调用规则）"""
    try:
        # 优先从项目根目录加载
        if _SKILL_MD_PATH.exists():
            return _SKILL_MD_PATH.read_text(encoding="utf-8").strip()
        # 回退：从服务器端 prompts 目录加载
        server_skill_path = (
            Path(__file__).resolve().parent.parent / "data" / "prompts" / "NOTES.md"
        )
        if server_skill_path.exists():
            return server_skill_path.read_text(encoding="utf-8").strip()
    except Exception as e:
        logger.warning(f"[sub_agent] 加载 SKILL.md 失败: {e}")
    return ""


def _load_skills_list() -> str:
    """加载可用技能列表文本"""
    try:
        from prompts.system_prompt import _get_cached_skill_list_text
        return _get_cached_skill_list_text()
    except Exception as e:
        logger.warning(f"[sub_agent] 加载技能列表失败: {e}")
    return ""


def _build_sub_agent_system_prompt(
    parent_system_prompt: str,
    task: str = "",
    device_id: str = "default",
) -> str:
    """构建子 Agent 的完整系统提示词

    结构：父 Agent 提供的提示词 + 向量记忆上下文 + SKILL.md + 可用技能列表

    与主 Agent 自动同步的基础设施：
    1. 向量记忆系统：通过 memory_manager.get_memory_context(task) 检索相关记忆
    2. Skill 系统：通过 _load_skills_list() 加载所有可用技能
    3. 工具系统：通过 _get_all_tool_schemas() 动态获取所有工具 schema
    4. 对话历史：通过 _get_recent_history_context() 获取最近对话

    Args:
        parent_system_prompt: 父 Agent 提供的系统提示词
        task: 子 Agent 的任务内容（用于向量记忆检索）
        device_id: 设备 ID（与主 Agent 共享，用于记忆检索）
    """
    parts = [parent_system_prompt.strip()]

    # === 1. 注入向量记忆上下文（与主 Agent 自动同步） ===
    # 主 Agent 在 chat/history.py:204-213 注入记忆，子 Agent 同样注入
    if task:
        try:
            from memory.memory_manager import memory_manager
            if memory_manager.enabled:
                memory_context = memory_manager.get_memory_context(task)
                if memory_context:
                    parts.append(f"\n\n---\n\n## 记忆上下文（与主 Agent 共享）\n\n{memory_context}")
                    logger.info(
                        f"[sub_agent] 向量记忆已注入: {len(memory_context)} 字符"
                    )
        except Exception as e:
            logger.warning(f"[sub_agent] 向量记忆检索失败: {type(e).__name__}: {e}")

    # === 2. 注入最近对话历史（与主 Agent 共享长期记忆） ===
    if device_id:
        try:
            history_ctx = _get_recent_history_context(device_id, limit=10)
            if history_ctx:
                parts.append(f"\n\n---\n\n## 最近对话历史（与主 Agent 共享）\n\n{history_ctx}")
        except Exception as e:
            logger.warning(f"[sub_agent] 对话历史加载失败: {type(e).__name__}: {e}")

    # === 3. 追加 SKILL.md（技能调用规则） ===
    skill_md = _load_skill_md()
    if skill_md:
        parts.append(f"\n\n---\n\n## 子 Agent 技能调用规则（自动注入）\n\n{skill_md}")

    # === 4. 追加可用技能列表（与主 Agent 自动同步） ===
    skills_list = _load_skills_list()
    if skills_list:
        parts.append(f"\n\n---\n\n{skills_list}")

    # === 5. 追加子 Agent 专用提示 ===
    parts.append(
        "\n\n---\n\n## 子 Agent 专用规则\n\n"
        "你是一个子 Agent，由父 Agent 创建用于执行独立任务。请遵守：\n"
        "1. 你的回复不会直接显示给用户，只会返回给父 Agent\n"
        "2. 你可以调用所有工具（包括 sub_agent 自身，但避免过度递归）\n"
        "3. 你与主 Agent 共享长期记忆系统（同一设备 ID）\n"
        "4. 完成任务后给出简洁的最终回复，包含执行结果和关键信息\n"
        "5. 如果任务无法完成，明确说明原因和建议\n"
    )

    return "".join(parts)


# ============================================
# 子 Agent 运行器
# ============================================
def _get_main_event_loop() -> Optional[asyncio.AbstractEventLoop]:
    """获取主事件循环（从 chat.router 模块级变量）"""
    try:
        from chat.router import _main_event_loop
        return _main_event_loop
    except Exception:
        pass
    # 回退：尝试获取当前运行的事件循环
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return loop
    except Exception:
        pass
    return None


def _sync_dispatch_tool(
    name: str,
    args: Dict[str, Any],
    device_id: str,
    main_loop: asyncio.AbstractEventLoop,
    timeout: int = 600,
    sub_event_handler: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> Dict[str, Any]:
    """同步工具调度器：在主事件循环上执行异步 dispatch_tool

    子 Agent 的工具调用循环运行在线程池中，需要通过 run_coroutine_threadsafe
    在主事件循环上调度异步工具（MCP WebSocket、deep_search 等）。

    Args:
        name: 工具名
        args: 工具参数
        device_id: 客户端设备 ID
        main_loop: 主事件循环
        timeout: 超时秒数
        sub_event_handler: 可选子事件回调，用于复杂工具（deep_search 等）
            向父级 Agent 透传内部子事件流

    Returns:
        工具执行结果字典
    """
    from langgraph_integration.tool_dispatcher import dispatch_tool

    try:
        future = asyncio.run_coroutine_threadsafe(
            dispatch_tool(name, args, device_id, sub_event_handler=sub_event_handler),
            main_loop,
        )
        return future.result(timeout=timeout)
    except Exception as e:
        logger.error(
            f"[sub_agent] 工具调度失败: {name}: {type(e).__name__}: {e}",
            exc_info=True,
        )
        return {"error": f"{type(e).__name__}: {str(e)[:500]}"}


def _build_sub_agent_tool_executor(
    device_id: str,
    main_loop: asyncio.AbstractEventLoop,
    depth: int = 1,
    event_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    parent_agent_id: Optional[str] = None,
):
    """构建子 Agent 的工具执行器

    Args:
        device_id: 客户端设备 ID
        main_loop: 主事件循环
        depth: 递归深度（用于日志和限制）
        event_callback: 事件回调（透传到递归子 Agent，实现多层事件透传）
        parent_agent_id: 当前子 Agent 的 ID（作为递归子 Agent 的父 ID）

    Returns:
        tool_executor(name, args) -> result_dict
    """
    max_depth = 3  # 最大递归深度

    def tool_executor(
        name: str,
        args: Dict[str, Any],
        sub_event_handler: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
        logger.info(
            f"[sub_agent] [depth={depth}] 工具调用: {name}({json.dumps(args, ensure_ascii=False)[:200]})"
        )

        # 递归调用 sub_agent
        if name == "sub_agent":
            if depth >= max_depth:
                logger.warning(
                    f"[sub_agent] [depth={depth}] 达到最大递归深度 {max_depth}，拒绝嵌套调用"
                )
                return {
                    "error": f"已达到最大递归深度 {max_depth}，无法继续创建子 Agent"
                }
            # 解析参数
            list_models_only = bool(args.get("list_models_only", False))
            if list_models_only:
                return {"models": list_available_models()}
            task = str(args.get("task", "")).strip()
            system_prompt = str(args.get("system_prompt", "")).strip()
            if not task or not system_prompt:
                return {"error": "task 和 system_prompt 不能为空"}
            sub_model = str(args.get("model", "qwen3.6")).strip() or "qwen3.6"
            sub_max_steps = int(args.get("max_steps", _DEFAULT_MAX_STEPS))
            sub_enable_thinking = bool(args.get("enable_thinking", False))
            # 递归调用（传递 event_callback 实现多层事件透传）
            # 同时透传 sub_event_handler，使深层子 Agent 的内部事件也能回传
            effective_callback = event_callback
            if sub_event_handler:
                def _wrapped_callback(event: Dict[str, Any]) -> None:
                    try:
                        sub_event_handler(event)
                    except Exception:
                        pass
                    if event_callback:
                        try:
                            event_callback(event)
                        except Exception:
                            pass
                effective_callback = _wrapped_callback
            return sync_run_sub_agent(
                task=task,
                system_prompt=system_prompt,
                model=sub_model,
                max_steps=sub_max_steps,
                device_id=device_id,
                main_loop=main_loop,
                depth=depth + 1,
                enable_thinking=sub_enable_thinking,
                event_callback=effective_callback,
                parent_agent_id=parent_agent_id,
            )

        # 其他工具统一通过 dispatch_tool 调度（透传 sub_event_handler 以支持 deep_search 等复杂工具的子事件）
        return _sync_dispatch_tool(name, args or {}, device_id, main_loop, sub_event_handler=sub_event_handler)

    return tool_executor


def _is_model_served_by_lm_studio(target_model: str) -> bool:
    """检查目标模型是否已经在 LM Studio 中加载（通过 /v1/models API 查询）

    避免不必要的模型切换，防止杀死正在使用的 llama-server 进程。

    Args:
        target_model: 目标模型名（config.MODELS 中的 key）

    Returns:
        True 如果模型已经在 LM Studio 中加载
    """
    try:
        import config as cfg
        import urllib.request
        import json as _json

        mcfg = cfg.get_model_config(target_model) or {}
        served_name = mcfg.get("served_name", target_model)

        url = f"http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}/v1/models"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = _json.loads(resp.read().decode("utf-8"))

        served_models = [m.get("id", "") for m in data.get("data", [])]
        # 精确匹配或包含匹配
        return any(served_name == m or served_name in m for m in served_models)
    except Exception as e:
        logger.warning(f"[sub_agent] 查询 LM Studio 模型列表失败: {e}")
        return False


def _switch_model_safely(target_model: str, reason: str = "") -> tuple:
    """安全切换模型，返回 (success, previous_model, error)

    优化：如果目标模型已经在 LM Studio 中加载，跳过切换，避免杀死正在使用的进程。

    Args:
        target_model: 目标模型名
        reason: 切换原因

    Returns:
        (success, previous_model, error_msg)
    """
    try:
        import config as cfg
        from model_manager import model_manager

        previous_model = model_manager._current_model

        # 优化1：如果目标模型就是当前进程管理的模型，且正在运行，跳过切换
        if target_model == previous_model and model_manager.is_running:
            logger.info(f"[sub_agent] 模型 {target_model} 已是当前模型且在运行，跳过切换")
            return True, previous_model, ""

        # 优化2：如果目标模型已经在 LM Studio 中加载（即使当前进程不知道），跳过切换
        if _is_model_served_by_lm_studio(target_model):
            logger.info(
                f"[sub_agent] 模型 {target_model} 已在 LM Studio 中加载，跳过切换"
                f"（避免杀死正在使用的 llama-server）"
            )
            # 更新 model_manager 的当前模型记录，避免后续不必要的切换
            try:
                model_manager._current_model = target_model
            except Exception:
                pass
            return True, previous_model, ""

        # 需要切换模型
        if target_model != previous_model:
            logger.info(
                f"[sub_agent] 切换模型: {previous_model} → {target_model} (reason={reason})"
            )
        else:
            logger.info(f"[sub_agent] 当前模型 {target_model} 未运行，尝试加载")

        switch_result = model_manager.switch_to_model(target_model, reason=reason)
        if switch_result.get("success"):
            return True, previous_model, ""
        return False, previous_model, switch_result.get("error", "切换失败")

    except Exception as e:
        logger.error(f"[sub_agent] 模型切换异常: {type(e).__name__}: {e}", exc_info=True)
        return False, None, f"{type(e).__name__}: {e}"


def _restore_model(previous_model: Optional[str], reason: str = "") -> None:
    """恢复到之前的模型"""
    if previous_model is None:
        return
    try:
        import config as cfg
        from model_manager import model_manager
        current = model_manager._current_model
        if current == previous_model:
            return
        logger.info(
            f"[sub_agent] 恢复模型: {current} → {previous_model} (reason={reason})"
        )
        model_manager.switch_to_model(previous_model, reason=f"restore: {reason}")
    except Exception as e:
        logger.error(f"[sub_agent] 恢复模型失败: {type(e).__name__}: {e}")


def _create_sub_agent_llm(model_name: str, enable_thinking: bool = False):
    """为子 Agent 创建 LLM 客户端实例

    Args:
        model_name: 模型名（必须在 config.MODELS 中）
        enable_thinking: 是否启用思考模式（默认 False）
            - 子 Agent 默认禁用思考模式以加速响应（思考模式会让简单任务耗时从 ~10s 变为 ~90s）
            - 思考模式还会消耗大量 max_tokens，可能导致回复被截断
            - 如需复杂推理，可由父 Agent 在 system_prompt 中要求子 Agent "仔细思考"

    Returns:
        LMStudioClient 实例（已配置为目标模型）
    """
    import config as cfg
    from llm.client import LMStudioClient

    client = LMStudioClient()
    mcfg = cfg.get_model_config(model_name) or {}
    if mcfg:
        client.model = mcfg.get("served_name", model_name)
        client.context_window = mcfg.get("context_length", mcfg.get("max_model_len", 32768))
        # 子 Agent 默认禁用思考模式（加速响应 + 防止 max_tokens 耗尽）
        client.enable_thinking = enable_thinking
        logger.info(
            f"[sub_agent] LLM 客户端已配置: model={client.model}, "
            f"context_window={client.context_window}, thinking={client.enable_thinking}"
        )
    else:
        # 未配置的模型，使用默认参数
        client.model = model_name
        client.context_window = 32768
        client.enable_thinking = False
        logger.warning(
            f"[sub_agent] 模型 {model_name} 未在 config 中配置，使用默认参数"
        )

    return client


def _get_all_tool_schemas() -> List[Dict[str, Any]]:
    """获取所有工具 schema（MCP + 服务器端 + sub_agent）"""
    tools: List[Dict[str, Any]] = []

    # MCP 工具
    try:
        from mcp_proxy.router import MCP_TOOL_SCHEMAS
        tools.extend(MCP_TOOL_SCHEMAS or [])
    except Exception as e:
        logger.warning(f"[sub_agent] 加载 MCP_TOOL_SCHEMAS 失败: {e}")

    # load_skill 工具
    try:
        from llm.client import LOAD_SKILL_TOOL
        tools.append(LOAD_SKILL_TOOL)
    except Exception as e:
        logger.warning(f"[sub_agent] 加载 LOAD_SKILL_TOOL 失败: {e}")

    # sub_agent 工具自身（支持递归）
    tools.append(SUB_AGENT_TOOL_SCHEMA)

    logger.info(f"[sub_agent] 已加载 {len(tools)} 个工具 schema")
    return tools


def _get_recent_history_context(device_id: str, limit: int = 10) -> str:
    """获取最近的对话历史作为上下文（共享长期记忆）

    Args:
        device_id: 设备 ID
        limit: 最多获取的消息数

    Returns:
        格式化的历史上下文文本（空字符串表示无历史）
    """
    try:
        from chat.history import get_history
        history = get_history(device_id=device_id, limit=limit)
        if not history:
            return ""
        lines = []
        for msg in history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            ts = msg.get("timestamp", "")
            # 截断过长的内容
            if len(content) > 500:
                content = content[:500] + "..."
            lines.append(f"[{ts}] [{role}]: {content}")
        return "\n".join(lines)
    except Exception as e:
        logger.warning(f"[sub_agent] 获取历史上下文失败: {e}")
        return ""


def sync_run_sub_agent(
    task: str,
    system_prompt: str,
    model: str = "qwen3.6",
    max_steps: int = _DEFAULT_MAX_STEPS,
    device_id: Optional[str] = None,
    main_loop: Optional[asyncio.AbstractEventLoop] = None,
    depth: int = 1,
    enable_thinking: bool = False,
    event_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    parent_agent_id: Optional[str] = None,
) -> Dict[str, Any]:
    """同步运行子 Agent（供 tool_executor 调用）

    Args:
        task: 任务内容
        system_prompt: 父 Agent 提供的系统提示词
        model: 模型名（默认 qwen3.6）
        max_steps: 最大工具调用轮次
        device_id: 客户端设备 ID
        main_loop: 主事件循环（None 时自动获取）
        depth: 递归深度
        enable_thinking: 是否启用思考模式（默认 False，加速响应）
        event_callback: 事件回调函数，用于流式透传子 Agent 事件到前端
            回调接收的事件类型：
            - {"type": "lifecycle", "action": "start", "agent_id": ..., "task": ..., "model": ...}
            - {"type": "lifecycle", "action": "end", "agent_id": ..., "elapsed": ..., "steps": ...}
            - {"type": "thinking", "content": "..."}  # 思考片段
            - {"type": "reply_chunk", "content": "..."}  # 回复片段
            - {"type": "tool_start", "name": "...", "args": {...}}  # 工具调用开始
            - {"type": "tool_result", "name": "...", "result": {...}}  # 工具调用结果
        parent_agent_id: 父 Agent ID（用于可视化图谱构建父子关系）

    Returns:
        {"reply": str, "steps": int, "elapsed": float, "model": str, "agent_id": str}
        或 {"error": str}
    """
    import uuid

    start_time = time.time()
    agent_id = str(uuid.uuid4())
    log_prefix = f"[sub_agent] [depth={depth}] [agent_id={agent_id[:8]}]"

    # 参数校验
    if not task or not task.strip():
        return {"error": "task 不能为空"}
    if not system_prompt or not system_prompt.strip():
        return {"error": "system_prompt 不能为空"}

    task = task.strip()
    system_prompt = system_prompt.strip()
    model = (model or "qwen3.6").strip()
    max_steps = max(1, min(int(max_steps), 100))

    # 发送生命周期开始事件
    if event_callback:
        try:
            event_callback({
                "type": "lifecycle",
                "action": "start",
                "agent_id": agent_id,
                "parent_agent_id": parent_agent_id,
                "task": task[:500],
                "model": model,
                "depth": depth,
                "timestamp": time.time(),
            })
        except Exception as e:
            logger.warning(f"{log_prefix} 生命周期开始事件发送失败: {e}")

    def _safe_emit(event: Dict[str, Any]) -> None:
        """安全发送事件到回调"""
        if not event_callback:
            return
        try:
            event["agent_id"] = agent_id
            event["depth"] = depth
            if "timestamp" not in event:
                event["timestamp"] = time.time()
            event_callback(event)
        except Exception as e:
            logger.warning(f"{log_prefix} 事件发送失败: {e}")

    # 获取主事件循环
    if main_loop is None:
        main_loop = _get_main_event_loop()
    if main_loop is None:
        _safe_emit({"type": "lifecycle", "action": "error", "error": "无法获取主事件循环"})
        return {"error": "无法获取主事件循环，工具调用不可用"}

    # 获取设备 ID
    if not device_id:
        try:
            from langgraph_integration.tool_dispatcher import _get_default_device_id
            device_id = _get_default_device_id()
        except Exception:
            device_id = "default-device"

    logger.info(
        f"{log_prefix} 启动子 Agent: model={model}, max_steps={max_steps}, "
        f"device={device_id}, task_len={len(task)}"
    )

    # 构建完整系统提示词（包含向量记忆、对话历史、SKILL.md、技能列表）
    full_system_prompt = _build_sub_agent_system_prompt(
        parent_system_prompt=system_prompt,
        task=task,
        device_id=device_id,
    )

    # 模型切换
    model_switched = False
    previous_model = None
    switch_ok, prev_model, switch_err = _switch_model_safely(model, reason=f"sub_agent depth={depth}")
    if not switch_ok:
        return {"error": f"模型 {model} 切换失败: {switch_err}"}
    model_switched = True
    previous_model = prev_model

    try:
        # 创建子 Agent LLM 客户端
        client = _create_sub_agent_llm(model, enable_thinking=enable_thinking)

        # 构建消息数组
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": task},
        ]

        # 获取所有工具
        tools = _get_all_tool_schemas()

        # 构建工具执行器（传递 event_callback 用于递归调用时透传事件）
        tool_executor = _build_sub_agent_tool_executor(
            device_id, main_loop, depth,
            event_callback=_safe_emit,
            parent_agent_id=agent_id,
        )

        # 运行工具调用循环（带流式错误重试，最多 3 次尝试）
        final_reply = ""
        steps_completed = 0
        tools_used: List[str] = []
        max_retries = 3
        retry_count = 0

        logger.info(f"{log_prefix} 开始工具调用循环, {len(tools)} 个工具可用")

        while retry_count < max_retries:
            retry_count += 1
            attempt_reply = ""
            attempt_error = None

            try:
                for event in client.chat_with_tools_iter(
                    messages=messages,
                    tools=tools,
                    tool_executor=tool_executor,
                    max_steps=max_steps,
                ):
                    event_type = event.get("type", "")

                    if event_type == "reply_chunk":
                        content = event.get("content", "")
                        attempt_reply += content
                        # 流式透传回复片段到前端
                        _safe_emit({"type": "reply_chunk", "content": content})
                    elif event_type == "reply":
                        content = event.get("content", "")
                        if content:
                            attempt_reply = content
                        _safe_emit({"type": "reply", "content": attempt_reply})
                    elif event_type == "thinking_chunk":
                        content = event.get("content", "")
                        _safe_emit({"type": "thinking_chunk", "content": content})
                    elif event_type == "thinking":
                        _safe_emit({"type": "thinking", "content": event.get("content", "")})
                    elif event_type == "tool_start":
                        tool_name = event.get("name", "")
                        tool_args = event.get("args", {})
                        tools_used.append(tool_name)
                        steps_completed += 1
                        logger.info(f"{log_prefix} 工具开始: {tool_name} (step {steps_completed}/{max_steps})")
                        # 透传工具调用开始事件
                        _safe_emit({
                            "type": "tool_start",
                            "name": tool_name,
                            "args": tool_args,
                            "step": steps_completed,
                        })
                    elif event_type == "tool_result":
                        tool_name = event.get("name", "")
                        result = event.get("result", {})
                        if isinstance(result, dict) and "error" in result:
                            logger.warning(
                                f"{log_prefix} 工具 {tool_name} 返回错误: {str(result['error'])[:200]}"
                            )
                        else:
                            logger.info(f"{log_prefix} 工具 {tool_name} 完成")
                        # 透传工具调用结果事件
                        _safe_emit({
                            "type": "tool_result",
                            "name": tool_name,
                            "result": result,
                        })
                    elif event_type == "sub_event":
                        # 透传子工具的子事件（deep_search/claude_code/execute_action 的子事件）
                        _safe_emit({
                            "type": "sub_event",
                            "parent_tool": event.get("parent_tool", ""),
                            "event": event.get("event", {}),
                        })
                    elif event_type == "error":
                        err_msg = event.get("message", "未知错误")
                        logger.error(f"{log_prefix} 工具调用循环错误: {err_msg}")
                        attempt_error = err_msg
                        break
                    elif event_type == "done":
                        logger.info(
                            f"{log_prefix} 工具调用循环完成: steps={steps_completed}, "
                            f"tools_used={tools_used}"
                        )
                        attempt_error = None
                        break
            except Exception as e:
                attempt_error = f"{type(e).__name__}: {e}"
                logger.error(f"{log_prefix} 工具调用循环异常: {attempt_error}")

            # 如果成功完成（无错误且有回复），保存回复并退出
            if attempt_error is None and attempt_reply:
                final_reply = attempt_reply
                break

            # 如果有错误且重试次数未用完，等待后重试
            if attempt_error and retry_count < max_retries:
                logger.warning(
                    f"{log_prefix} 流式错误，{2}秒后重试 ({retry_count}/{max_retries}): {attempt_error[:200]}"
                )
                time.sleep(2)
                continue

            # 所有重试用完，保存部分回复并退出
            if attempt_reply:
                final_reply = attempt_reply
                break

            # 如果所有重试都失败，返回错误
            if attempt_error:
                _safe_emit({
                    "type": "lifecycle",
                    "action": "error",
                    "error": attempt_error[:500],
                })
                return {
                    "error": f"子 Agent 执行错误（重试 {retry_count} 次后失败）: {attempt_error[:500]}",
                    "partial_reply": final_reply[:2000],
                    "steps": steps_completed,
                    "elapsed": time.time() - start_time,
                    "agent_id": agent_id,
                }

        elapsed = time.time() - start_time
        logger.info(
            f"{log_prefix} 子 Agent 完成: steps={steps_completed}, "
            f"elapsed={elapsed:.1f}s, reply_len={len(final_reply)}, retries={retry_count}"
        )

        # 发送生命周期结束事件
        _safe_emit({
            "type": "lifecycle",
            "action": "end",
            "elapsed": elapsed,
            "steps": steps_completed,
            "tools_used": tools_used,
            "reply_length": len(final_reply),
            "retries": retry_count,
        })

        return {
            "reply": final_reply,
            "steps": steps_completed,
            "tools_used": tools_used,
            "elapsed": elapsed,
            "model": model,
            "retries": retry_count,
            "agent_id": agent_id,
        }

    except Exception as e:
        logger.error(f"{log_prefix} 子 Agent 异常: {type(e).__name__}: {e}", exc_info=True)
        return {
            "error": f"子 Agent 异常: {type(e).__name__}: {str(e)[:500]}",
            "elapsed": time.time() - start_time,
        }
    finally:
        # 恢复原模型
        if model_switched:
            _restore_model(previous_model, reason=f"sub_agent depth={depth} done")


async def run_sub_agent(args: Dict[str, Any], device_id: Optional[str] = None) -> Dict[str, Any]:
    """异步运行子 Agent（供 tool_dispatcher 调用）

    在线程池中执行 sync_run_sub_agent，避免阻塞事件循环。

    Args:
        args: 工具参数
        device_id: 客户端设备 ID

    Returns:
        子 Agent 执行结果
    """
    list_models_only = bool(args.get("list_models_only", False))
    if list_models_only:
        return {"models": list_available_models()}

    task = str(args.get("task", "")).strip()
    system_prompt = str(args.get("system_prompt", "")).strip()
    if not task:
        return {"error": "task 不能为空"}
    if not system_prompt:
        return {"error": "system_prompt 不能为空"}

    model = str(args.get("model", "qwen3.6")).strip() or "qwen3.6"
    max_steps = int(args.get("max_steps", _DEFAULT_MAX_STEPS))
    enable_thinking = bool(args.get("enable_thinking", False))

    # 获取主事件循环
    main_loop = _get_main_event_loop()
    if main_loop is None:
        try:
            main_loop = asyncio.get_running_loop()
        except Exception:
            return {"error": "无法获取主事件循环"}

    # 在线程池中执行同步函数
    return await asyncio.to_thread(
        sync_run_sub_agent,
        task=task,
        system_prompt=system_prompt,
        model=model,
        max_steps=max_steps,
        device_id=device_id,
        main_loop=main_loop,
        depth=1,
        enable_thinking=enable_thinking,
    )
