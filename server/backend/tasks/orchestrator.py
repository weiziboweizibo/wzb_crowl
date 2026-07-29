"""任务编排器

负责执行到期的定时任务：
  1. 构造独立 messages 数组（与主对话上下文隔离）
  2. 调用主模型（qwen3.6）执行任务内容
  3. 模型可调用本地工具（web_search、deep_search 等）完成任务
  4. 收集模型回复作为任务结果
  5. 更新任务状态为 succeeded/failed

参考 DeepSearchOrchestrator 的 _call_lm_studio 方法实现上下文隔离。
"""
import json
import time
import urllib.request
import urllib.error
from typing import Any, Dict, List, Optional, Tuple

import config as cfg
from safety import get_logger
from llm.stream_parser import parse_thinking_content

logger = get_logger("tasks.orchestrator")


# ============================================
# 系统提示词
# ============================================
_SYSTEM_PROMPT = """你是一个定时任务执行助手。你正在执行一个之前由用户安排的定时任务。

## 你的职责
1. 根据任务内容，完成用户要求的操作
2. 如果任务需要联网搜索，使用 web_search 或 deep_search 工具
3. 如果任务只是提醒，直接生成提醒消息
4. 任务执行完毕后，给出简洁的完成报告

## 注意事项
- 你是在后台独立执行任务，不与用户实时对话
- 任务内容可能包含具体的执行时间点，请根据当前时间判断
- 如果任务内容不明确，尽你所能合理解释并执行
- 回复要简洁明了，直接说明你做了什么、结果如何

## 可用工具
- web_search：联网搜索
- deep_search：深度搜索（多轮搜索 + 报告生成）
- load_skill：加载技能文件
- finish_task：完成任务并提交结果（必须调用）

## 最终输出
你必须调用 finish_task 工具来结束任务，提交执行结果。
"""


_FINISH_TASK_TOOL = {
    "type": "function",
    "function": {
        "name": "finish_task",
        "description": "完成任务并提交执行结果。任务执行完毕后必须调用此工具。",
        "parameters": {
            "type": "object",
            "properties": {
                "result": {
                    "type": "string",
                    "description": "任务执行结果的描述（做了什么、结果如何）",
                },
                "success": {
                    "type": "boolean",
                    "description": "任务是否执行成功",
                    "default": True,
                },
            },
            "required": ["result"],
        },
    },
}


class TaskOrchestrator:
    """任务编排器

    复用主模型（qwen3.6）通过 LM Studio OpenAI 兼容 API 执行定时任务。
    通过独立 messages 数组实现上下文隔离，不与主对话共享历史。
    """

    def __init__(self):
        model_name = cfg.DEFAULT_MODEL
        mcfg = cfg.get_model_config(model_name) or {}
        self.model_name = model_name
        self.model = mcfg.get("served_name", model_name)
        self.base_url = f"http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}/v1"
        self.api_key = cfg.API_KEY
        self.timeout = 300.0  # 单次调用超时 5 分钟
        self.max_steps = 5    # 最多工具调用轮次
        self.enable_thinking = mcfg.get("enable_thinking", True)
        logger.info(
            f"[TaskOrchestrator] 初始化: model={self.model}, "
            f"base_url={self.base_url}, timeout={self.timeout}s, max_steps={self.max_steps}"
        )

    def execute_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """执行单个定时任务

        Args:
            task: 任务字典（包含 task_id, content, title, device_id 等）

        Returns:
            {
                "success": bool,
                "result": str,    # 执行结果
                "error": str,     # 失败原因（失败时）
                "timeline": list, # 思考+工具调用+回复的时间线（与主对话格式一致）
            }
        """
        task_id = task.get("task_id", "")
        content = task.get("content", "")
        title = task.get("title", "")
        device_id = task.get("device_id", "")

        logger.info(
            f"[TaskOrchestrator] 开始执行任务: task_id={task_id}, "
            f"title={title}, content='{content[:100]}', device={device_id}"
        )

        if not content:
            return {"success": False, "result": "", "error": "任务内容为空"}

        # 构造独立 messages 数组（上下文隔离）
        current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        user_message = (
            f"当前时间：{current_time}\n\n"
            f"请执行以下定时任务：\n"
            f"任务标题：{title or '无'}\n"
            f"任务内容：{content}\n\n"
            f"请根据任务内容完成操作，完成后调用 finish_task 提交结果。"
        )

        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        # 工具调用循环
        tools = self._get_available_tools()
        final_result = ""
        final_success = True
        final_error = ""
        # timeline 收集：与主对话格式一致，前端可直接用 addBotMessageFromTimeline 渲染
        timeline: List[Dict[str, Any]] = []

        for step in range(self.max_steps):
            logger.info(f"[TaskOrchestrator] 任务 {task_id} 第 {step + 1}/{self.max_steps} 轮调用模型")

            response = self._call_lm_studio(messages, tools)
            if "error" in response:
                final_success = False
                final_error = response["error"]
                break

            assistant_content = response.get("content", "")
            thinking_content = response.get("thinking", "")
            tool_calls = response.get("tool_calls", [])

            # 收集思考内容到 timeline
            if thinking_content:
                timeline.append({"type": "thinking", "content": thinking_content})

            # 如果没有工具调用，直接结束
            if not tool_calls:
                final_result = assistant_content or "任务已执行（无工具调用）"
                # 收集最终回复到 timeline
                if final_result:
                    timeline.append({"type": "reply", "content": final_result})
                break

            # 记录 assistant 消息（含工具调用，传原始 content 给 LM Studio）
            assistant_msg: Dict[str, Any] = {"role": "assistant", "content": assistant_content}
            if tool_calls:
                assistant_msg["tool_calls"] = tool_calls
            messages.append(assistant_msg)

            # 执行工具调用
            finished = False
            for tc in tool_calls:
                func = tc.get("function", {})
                tool_name = func.get("name", "")
                tool_args_str = func.get("arguments", "{}")
                tool_call_id = tc.get("id", "")

                try:
                    tool_args = json.loads(tool_args_str) if isinstance(tool_args_str, str) else tool_args_str
                except json.JSONDecodeError:
                    tool_args = {}

                logger.info(
                    f"[TaskOrchestrator] 任务 {task_id} 工具调用: {tool_name}({tool_args})"
                )

                # 检查是否调用 finish_task
                if tool_name == "finish_task":
                    final_result = tool_args.get("result", assistant_content or "")
                    final_success = tool_args.get("success", True)
                    finished = True
                    # 收集 finish_task 工具调用到 timeline（result 作为回复展示）
                    timeline.append({
                        "type": "tool",
                        "name": tool_name,
                        "args": tool_args,
                        "result": {"ok": True},
                    })
                    # 最终回复内容
                    if final_result:
                        timeline.append({"type": "reply", "content": final_result})
                    # 回复工具结果
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "name": tool_name,
                        "content": json.dumps({"ok": True}, ensure_ascii=False),
                    })
                    break

                # 执行其他工具
                tool_result = self._execute_tool(tool_name, tool_args, device_id)
                # 收集工具调用到 timeline
                timeline.append({
                    "type": "tool",
                    "name": tool_name,
                    "args": tool_args,
                    "result": tool_result,
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "name": tool_name,
                    "content": json.dumps(tool_result, ensure_ascii=False)[:8000],
                })

            if finished:
                break
        else:
            # 达到最大轮次仍未调用 finish_task
            final_result = final_result or "任务执行达到最大轮次，自动结束"
            if final_result:
                timeline.append({"type": "reply", "content": final_result})
            logger.warning(
                f"[TaskOrchestrator] 任务 {task_id} 达到最大轮次 {self.max_steps}，自动结束"
            )

        logger.info(
            f"[TaskOrchestrator] 任务完成: task_id={task_id}, "
            f"success={final_success}, result_len={len(final_result)}, "
            f"timeline_items={len(timeline)}"
        )

        return {
            "success": final_success,
            "result": final_result,
            "error": final_error if not final_success else "",
            "timeline": timeline,
        }

    def _call_lm_studio(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """调用 LM Studio OpenAI 兼容 API（非流式，带工具调用）

        参考 DeepSearchOrchestrator._call_lm_studio 实现。

        Returns:
            {
                "content": str,
                "tool_calls": List[Dict],
                "usage": {...},
            }
            或 {"error": str}
        """
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.4,
            "max_tokens": 2048,
            "stream": False,
        }
        if self.enable_thinking:
            payload["extra_body"] = {"enable_thinking": True, "preserve_thinking": True}

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        url = f"{self.base_url}/chat/completions"
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        t_start = time.time()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            elapsed = time.time() - t_start

            choice = data.get("choices", [{}])[0]
            msg = choice.get("message", {})
            raw_content = msg.get("content", "") or ""
            reasoning_content = msg.get("reasoning_content", "") or ""
            tool_calls = msg.get("tool_calls", []) or []
            usage = data.get("usage", {})

            # 用统一解析器分离思考和回复（与主对话一致）
            thinking, reply_content = parse_thinking_content(raw_content, reasoning_content)

            logger.info(
                f"[TaskOrchestrator] LM Studio 返回: content_len={len(raw_content)}, "
                f"thinking_len={len(thinking)}, reply_len={len(reply_content)}, "
                f"tool_calls={len(tool_calls)}, elapsed={elapsed:.1f}s, "
                f"tokens={usage.get('total_tokens', 0)}"
            )

            return {
                "content": reply_content,
                "thinking": thinking,
                "tool_calls": tool_calls,
                "usage": usage,
            }
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")[:500]
            logger.error(f"[TaskOrchestrator] LM Studio HTTP 错误 {e.code}: {err_body}")
            return {"error": f"HTTP {e.code}: {err_body}"}
        except Exception as e:
            logger.error(f"[TaskOrchestrator] LM Studio 调用失败: {type(e).__name__}: {e}")
            return {"error": f"{type(e).__name__}: {str(e)}"}

    def _get_available_tools(self) -> List[Dict[str, Any]]:
        """获取任务执行可用的工具列表"""
        tools = [_FINISH_TASK_TOOL]

        # 加入本地工具（web_search / deep_search / load_skill）
        try:
            from mcp_proxy.router import MCP_TOOL_SCHEMAS
            for schema in MCP_TOOL_SCHEMAS:
                name = schema.get("function", {}).get("name", "")
                if name in ("web_search", "deep_search", "claude_code", "openclaw_chat"):
                    tools.append(schema)
        except Exception as e:
            logger.warning(f"[TaskOrchestrator] 加载工具 schema 失败: {e}")

        # load_skill 工具
        try:
            from llm.client import LOAD_SKILL_TOOL
            tools.append(LOAD_SKILL_TOOL)
        except Exception:
            pass

        return tools

    def _execute_tool(self, name: str, args: dict, device_id: str) -> dict:
        """执行工具调用（本地工具直接执行，远程工具通过 WebSocket 回调）

        Args:
            name: 工具名
            args: 工具参数
            device_id: 设备 ID（用于 WebSocket 回调）

        Returns:
            工具执行结果字典
        """
        try:
            # web_search：服务器本地执行
            if name == "web_search":
                return self._exec_web_search(args)

            # deep_search：服务器本地执行
            if name == "deep_search":
                return self._exec_deep_search(args)

            # load_skill：服务器本地执行
            if name == "load_skill":
                return self._exec_load_skill(args)

            # openclaw_chat：服务器本地执行（通过 CLI 桥接，无需客户端 WebSocket）
            if name == "openclaw_chat":
                return self._exec_openclaw_chat(args)

            # claude_code：翻译为客户端 claude_create_session/claude_send_message
            if name == "claude_code":
                return self._exec_claude_code(args, device_id)

            # 其他工具：通过 MCP WebSocket 回调客户端（如果有连接）
            return self._exec_mcp_tool(name, args, device_id)
        except Exception as e:
            logger.error(f"[TaskOrchestrator] 工具执行失败 {name}: {type(e).__name__}: {e}")
            return {"error": f"{type(e).__name__}: {str(e)}"}

    def _exec_web_search(self, args: dict) -> dict:
        """执行 web_search"""
        from search.searxng_client import get_searxng_client

        query = str(args.get("query", "")).strip()
        if not query:
            return {"error": "query 不能为空"}

        max_results = args.get("max_results", 5)
        try:
            max_results = int(max_results)
        except (TypeError, ValueError):
            max_results = 5

        language = str(args.get("language", "zh-CN") or "zh-CN")
        time_range = str(args.get("time_range", "") or "")

        client = get_searxng_client()
        result = client.search(
            query=query,
            language=language,
            time_range=time_range,
            max_results=max_results,
        )
        return result

    def _exec_deep_search(self, args: dict) -> dict:
        """执行 deep_search"""
        from search.deep_search import get_deep_search_orchestrator

        query = str(args.get("query", "")).strip()
        if not query:
            return {"error": "query 不能为空"}

        max_rounds = args.get("max_rounds", 3)
        results_per_search = args.get("results_per_search", 8)

        orchestrator = get_deep_search_orchestrator()
        result = orchestrator.deep_search(
            query=query,
            max_rounds=max_rounds,
            results_per_search=results_per_search,
        )
        return result

    def _exec_load_skill(self, args: dict) -> dict:
        """执行 load_skill"""
        from prompts.system_prompt import load_skill

        skill_name = str(args.get("name", "")).strip()
        if not skill_name:
            return {"error": "技能名不能为空"}

        content = load_skill(skill_name)
        if content:
            return {"status": "loaded", "skill": skill_name, "content": content}
        return {"error": f"技能 '{skill_name}' 不存在"}

    def _exec_openclaw_chat(self, args: dict) -> dict:
        """执行 openclaw_chat（通过 OpenClawBridge CLI 桥接，无需客户端 WebSocket）"""
        import asyncio
        from openclaw.bridge import get_bridge

        message = str(args.get("message", "")).strip()
        if not message:
            return {"error": "message 不能为空"}

        session_id = args.get("session_id") or None
        if session_id:
            session_id = str(session_id).strip() or None

        logger.info(
            f"[TaskOrchestrator] 调用 OpenClaw: message_len={len(message)}, "
            f"session_id={session_id or '无'}"
        )

        bridge = get_bridge()
        try:
            # orchestrator 运行在线程池中，需要获取或创建事件循环
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # 如果当前在运行的事件循环中，需要新线程执行
                    import threading
                    result_holder = {}

                    def _run():
                        new_loop = asyncio.new_event_loop()
                        try:
                            result_holder["result"] = new_loop.run_until_complete(
                                bridge.chat(message, session_id=session_id)
                            )
                        finally:
                            new_loop.close()

                    t = threading.Thread(target=_run)
                    t.start()
                    t.join(timeout=240)
                    if "result" not in result_holder:
                        return {"error": "OpenClaw 调用超时（240s）"}
                    result = result_holder["result"]
                else:
                    result = loop.run_until_complete(bridge.chat(message, session_id=session_id))
            except RuntimeError:
                # 没有事件循环，创建一个新的
                loop = asyncio.new_event_loop()
                try:
                    result = loop.run_until_complete(bridge.chat(message, session_id=session_id))
                finally:
                    loop.close()

            if result.ok:
                logger.info(
                    f"[TaskOrchestrator] OpenClaw 调用成功: "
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
                logger.warning(f"[TaskOrchestrator] OpenClaw 调用失败: {result.error[:200]}")
                return {
                    "ok": False,
                    "error": result.error or "OpenClaw 调用失败（未知错误）",
                    "elapsed_ms": result.elapsed_ms,
                }
        except Exception as e:
            logger.error(f"[TaskOrchestrator] OpenClaw 调用异常: {type(e).__name__}: {e}")
            return {"error": f"OpenClaw 调用异常: {type(e).__name__}: {str(e)[:200]}"}

    def _exec_claude_code(self, args: dict, device_id: str) -> dict:
        """执行 claude_code 工具（翻译为客户端 claude_create_session/claude_send_message）

        cc-haha 运行在客户端本地，服务器通过 WebSocket 转发调用。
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

        # Claude Code 任务超时 600 秒（大型项目可能很久）
        CLAUDE_CODE_TIMEOUT = 600

        # ---- 模型调度：切换到 Claude Code 专用模型（Qwythos）----
        model_switched = False
        try:
            from model_manager import model_manager
            claude_model = getattr(cfg, "CLAUDE_CODE_MODEL", "qwythos")
            if claude_model and claude_model != cfg.DEFAULT_MODEL:
                logger.info(f"[TaskOrchestrator] Claude Code 模型调度: 切换到 {claude_model}")
                switch_result = model_manager.switch_to_model(claude_model, reason="task_claude_code")
                model_switched = switch_result.get("success", False)
                if not model_switched:
                    logger.error(f"[TaskOrchestrator] 模型切换失败: {switch_result.get('error')}")
        except Exception as e:
            logger.error(f"[TaskOrchestrator] 模型调度异常: {type(e).__name__}: {e}")

        # ---- 通过 WebSocket 调用客户端 cc-haha ----
        try:
            if session_id:
                logger.info(f"[TaskOrchestrator] Claude Code 续接: project={project_path}, session={session_id}")
                translated_args = {
                    "session_id": session_id,
                    "message": message,
                    "project_path": project_path,
                }
                return self._exec_mcp_tool("claude_send_message", translated_args, device_id,
                                           timeout=CLAUDE_CODE_TIMEOUT)
            else:
                logger.info(f"[TaskOrchestrator] Claude Code 新建: project={project_path}")
                translated_args = {
                    "project_path": project_path,
                    "first_message": message,
                }
                return self._exec_mcp_tool("claude_create_session", translated_args, device_id,
                                           timeout=CLAUDE_CODE_TIMEOUT)
        finally:
            # ---- 恢复主模型 ----
            if model_switched:
                try:
                    from model_manager import model_manager
                    logger.info(f"[TaskOrchestrator] 恢复主模型 {cfg.DEFAULT_MODEL}")
                    model_manager.restore_default_model(reason="task_claude_code_done")
                except Exception as e:
                    logger.error(f"[TaskOrchestrator] 恢复主模型失败: {type(e).__name__}: {e}")

    def _exec_mcp_tool(self, name: str, args: dict, device_id: str,
                       timeout: int = 60) -> dict:
        """通过 MCP WebSocket 回调客户端执行工具"""
        import asyncio

        # 获取主事件循环（由 main.py 注入到 app.state.loop）
        try:
            from fastapi import FastAPI
            # 通过全局变量获取事件循环（在后台任务中，可以用 asyncio.get_event_loop）
            loop = asyncio.get_event_loop()
        except Exception:
            return {"error": "无法获取事件循环"}

        from mcp_proxy.websocket_manager import get_connection_manager
        manager = get_connection_manager()

        if not manager.is_connected(device_id):
            return {
                "error": f"设备 {device_id} 未通过 WebSocket 连接，无法执行工具 {name}。"
                         f"任务编排只能使用本地工具（web_search、deep_search）。"
            }

        async def _call():
            return await manager.call_tool(device_id, name, args, timeout=timeout)

        try:
            future = asyncio.run_coroutine_threadsafe(_call(), loop)
            return future.result(timeout=timeout + 10)
        except Exception as e:
            return {"error": f"WebSocket 工具调用失败: {type(e).__name__}: {str(e)}"}


# ============================================
# 全局单例
# ============================================
_orchestrator_instance: Optional[TaskOrchestrator] = None


def get_task_orchestrator() -> TaskOrchestrator:
    """获取任务编排器单例"""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = TaskOrchestrator()
    return _orchestrator_instance
