"""LM Studio LLM 客户端（服务器端无状态版）

设计为无状态：所有方法接受预先构建好的 messages 列表，
对话历史由 chat.history 模块按 device_id 持久化到 PostgreSQL。

保留原 legacy 客户端的功能：
- 对话 / 流式对话 / 工具调用循环
- 思考分离（reasoning_content 或 <LM_THINK></LM_THINK> 标签）
- 上下文分级压缩（10% / 60% 阈值）
- 多模态图片消息支持
- LM Studio 真实 token usage 读取
- 真实 context_window 自动获取
"""
import concurrent.futures
import json
import re
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime
from typing import List, Dict, Tuple, Iterator, Optional, Any

import config as cfg

# 支持在工具调用循环中向主对话暴露子事件流的工具集合
# sub_agent 也需要流式透传子 Agent 的思考/回复/工具调用事件到前端
_SUB_EVENT_TOOLS = {"deep_search", "claude_code", "execute_action", "sub_agent"}

# 工具名规范化函数（从 mcp_proxy.router 导入，避免重复实现；
# mcp_proxy.router 不依赖本模块，因此不会形成循环导入）
from mcp_proxy.router import normalize_tool_name

from safety import get_logger, degradation_manager, DegradationLevel
from .stream_parser import StreamThinkParser, parse_thinking_content
from metrics.token_speed_tracker import get_token_speed_tracker

logger = get_logger("llm")
_token_tracker = get_token_speed_tracker()


# ============================================
# 模块级常量
# ============================================
# load_skill 工具定义：用于工具调用循环中本地处理 load_skill
# 调用方使用：from llm.client import LOAD_SKILL_TOOL
LOAD_SKILL_TOOL = {
    "type": "function",
    "function": {
        "name": "load_skill",
        "description": (
            "加载技能的详细说明。调用后会返回该技能的完整内容（包括工具使用规则、操作流程等）。"
            "在需要执行特定任务时，先调用此函数加载相关技能，再按技能说明执行。"
            "技能名见系统提示词中的'可用技能'列表。"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "要加载的技能名称（可用技能列表中的名称，不含 .md 后缀）"
                }
            },
            "required": ["name"]
        }
    }
}


# ============================================
# 工具函数
# ============================================
def _now_ts() -> str:
    """返回当前时间的 'YYYY-MM-DD HH:MM:SS' 字符串"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _format_msg_for_llm(msg: Dict) -> Dict:
    """把带 timestamp 的历史消息格式化为发给 LLM 的消息（content 前加时间戳）。

    如果消息包含图片（images 字段），则返回 OpenAI 多模态 content 数组格式，
    文本部分放在最前面，图片紧随其后。
    """
    ts = msg.get("timestamp")
    content = msg.get("content", "")
    images = msg.get("images") or []
    text_prefix = f"[{ts}] {content}" if ts else content

    if images:
        content_parts: List[Dict[str, Any]] = [{"type": "text", "text": text_prefix}]
        for img in images:
            if isinstance(img, dict):
                mime = img.get("mime", "image/png")
                b64 = img.get("base64", "")
            else:
                mime = "image/png"
                b64 = str(img)
            # 去掉可能存在的 data URL 前缀
            if b64.startswith("data:"):
                b64 = b64.split(",", 1)[1] if "," in b64 else ""
            if b64:
                content_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64}"}
                })
        return {"role": msg["role"], "content": content_parts}

    return {"role": msg["role"], "content": text_prefix}


def _estimate_tokens(text: str) -> int:
    """粗略估算 token 数：字符数 / 4（中文偏保守）。"""
    return max(1, len(text) // 4)


def _estimate_message_tokens(msg: Dict) -> int:
    """估算单条消息的 token 数。"""
    content = msg.get("content") or ""
    images = msg.get("images") or []
    # role 和格式开销估算为 4 tokens
    base = _estimate_tokens(content) + 4
    # 图片按每张约 256 tokens 估算（vision 模型常见值）
    image_tokens = len(images) * 256
    return base + image_tokens


def _compress_tool_message(msg: Dict) -> None:
    """把 tool 结果压缩为只保留执行状态摘要。"""
    content = msg.get("content", "")
    try:
        data = json.loads(content)
    except Exception:
        return
    if not isinstance(data, dict):
        return
    simplified = {
        "executed": data.get("executed", False),
        "finished": data.get("finished", False),
    }
    if data.get("error"):
        simplified["error"] = str(data["error"])[:120]
    msg["content"] = json.dumps(simplified, ensure_ascii=False)


_THINK_PATTERN = re.compile(r'<LM_THINK>.*?</LM_THINK>', re.DOTALL)


def _compress_messages(messages: List[Dict], context_window: int) -> Tuple[List[Dict], float]:
    """上下文分级压缩。

    规则：
      - 累计占比 <= 10%：不压缩
      - 10% < 累计占比 <= 60%：对旧消息中的 tool 结果只保留 executed/finished/error 摘要
      - 累计占比 > 60%：对旧消息进一步删除 <LM_THINK>...</LM_THINK> 思考过程

    压缩按消息时间顺序进行（越旧的消息越早被压缩），最近的消息保持完整。
    返回 (压缩后的消息列表, 压缩率 0.0~1.0)。
    """
    if not messages or context_window <= 0:
        return messages, 0.0

    original_tokens = sum(_estimate_message_tokens(m) for m in messages)
    if original_tokens <= int(context_window * 0.1):
        return messages, 0.0

    compressed = [dict(m) for m in messages]  # 浅拷贝一层
    cumulative = 0
    level2_applied = 0
    level1_applied = 0

    for msg in compressed:
        cumulative += _estimate_message_tokens(msg)
        ratio = cumulative / context_window

        if ratio > 0.6:
            # Level 2：删除 assistant 中的思考过程
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                if isinstance(content, str):
                    new_content = _THINK_PATTERN.sub('', content).strip()
                    if new_content != content:
                        msg["content"] = new_content
                        level2_applied += 1
            # Level 2 也包含 Level 1 的 tool 压缩
            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1
        elif ratio > 0.1:
            # Level 1：tool 结果只保留执行摘要
            if msg.get("role") == "tool":
                _compress_tool_message(msg)
                level1_applied += 1

    compressed_tokens = sum(_estimate_message_tokens(m) for m in compressed)
    compression_rate = (original_tokens - compressed_tokens) / original_tokens if original_tokens > 0 else 0.0
    compression_rate = max(0.0, min(1.0, compression_rate))

    logger.info(
        f"[Context Compress] 窗口 {context_window}, 原始 {original_tokens} tokens, "
        f"压缩后 {compressed_tokens} tokens, 压缩率 {compression_rate:.1%}, "
        f"L1(tool)={level1_applied}, L2(think)={level2_applied}"
    )
    return compressed, compression_rate


def calc_compression_preview(messages: List[Dict], context_window: int) -> Tuple[List[Dict], float]:
    """仅计算压缩预览，不修改原始 messages，用于 /chat/context 接口展示压缩率。"""
    compressed, rate = _compress_messages(messages, context_window)
    return compressed, rate


# OpenAI SDK 可选导入（缺失时给出清晰错误）
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


class LMStudioClient:
    """LM Studio 客户端（OpenAI 兼容 API，服务器端无状态版）

    与 legacy 客户端的差异：
    - 不维护内部 conversation_history（由 chat.history 模块管理）
    - 不读写本地 JSON 文件（用 PostgreSQL 持久化）
    - 不支持远程模型 fallback（服务器端只有 LM Studio）
    - 不维护 token usage 状态（由调用方按需读取返回值）

    模块级 LOAD_SKILL_TOOL 常量定义在文件顶部，可直接 from llm.client import LOAD_SKILL_TOOL。
    """

    def __init__(self):
        if OpenAI is None:
            raise RuntimeError("缺少 openai 依赖，请执行: pip install openai")
        # LM Studio 内部地址（同一台服务器）
        mcfg = cfg.get_model_config(cfg.DEFAULT_MODEL) or {}
        self.model = mcfg.get("served_name", cfg.DEFAULT_MODEL)
        self.base_url = f"http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}/v1"
        self.api_key = cfg.API_KEY
        # 超时：UI-TARS 视觉推理可能较慢，默认 300s（与项目约束一致）
        self.timeout = 300.0
        # 上下文窗口：先从模型配置取 fallback，启动时尝试拉取真实值
        self.context_window = mcfg.get("context_length", mcfg.get("max_model_len", 32768))
        # 思考模式：qwen3.x 在 LM Studio 中默认开启 thinking 会严重拖慢首 token 与生成速度，
        # 因此通过 extra_body 强制关闭，避免简单任务耗时从 ~2s 飙升到 ~90s。
        self.enable_thinking = mcfg.get("enable_thinking", True)
        # 生成参数：max_tokens 与项目约束保持一致，防止工具调用链被截断
        self.temperature = 0.7
        self.max_tokens = 32768

        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            timeout=self.timeout,
        )

        # 最近一次调用的 token usage（仅用于 /chat/context 等只读展示，
        # 服务器端多设备共享同一客户端，这里只保留最后一次调用的值）
        self.last_prompt_tokens = 0
        self.last_completion_tokens = 0
        self.last_total_tokens = 0

        # 启动时尝试从 LM Studio 拉取真实 context_window
        self._load_real_context_window()
        logger.info(
            f"[LLM] 初始化完成: base_url={self.base_url}, model={self.model}, "
            f"context_window={self.context_window}, max_tokens={self.max_tokens}, "
            f"extra_body={self._get_extra_body()}"
        )

        # 模型预热：后台线程发送一个极短请求，让 llama-server 完成首次推理准备，
        # 显著降低后续真实对话的首 token 延迟。
        if getattr(cfg, "LLM_WARMUP_ENABLED", False):
            threading.Thread(target=self._warmup_model, daemon=True).start()

    # ============================================
    # context_window 自动获取
    # ============================================
    def _load_real_context_window(self):
        """尝试从 LM Studio 获取当前模型的真实上下文窗口长度。

        依次尝试：
          1. OpenAI 兼容 /v1/models
          2. LM Studio 私有 /api/v0/models
        匹配当前模型名（支持精确/包含/单模型回退）。
        """
        base = self.base_url.rstrip('/')
        root_base = base[:-3] if base.endswith('/v1') else base
        candidates = [
            (f"{base}/models", self.api_key, self.model),
            (f"{root_base}/api/v0/models", self.api_key, self.model),
        ]

        last_err = None
        for url, api_key, model_name in candidates:
            try:
                logger.info(f"[LLM] 尝试从 {url} 获取模型信息...")
                req = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
                with urllib.request.urlopen(req, timeout=5.0) as resp:
                    raw = resp.read().decode('utf-8')
                    data = json.loads(raw)

                models = data.get('data', []) or data.get('models', []) or data.get('result', [])
                logger.info(
                    f"[LLM] {url} 返回 {len(models)} 个模型: "
                    f"{json.dumps([m.get('id') or m.get('name') or m.get('model') for m in models], ensure_ascii=False)}"
                )

                ctx = self._find_context_window(models, model_name)
                if ctx and ctx > 0:
                    self.context_window = int(ctx)
                    logger.info(f"[LLM] 从 LM Studio 获取到真实 context_window: {self.context_window}")
                    return

                logger.info(f"[LLM] {url} 未返回可用的 context_window")
            except Exception as e:
                last_err = e
                logger.warning(f"[LLM] {url} 请求失败: {type(e).__name__}: {e}")
                continue

        if last_err:
            logger.warning(f"[LLM] 获取真实 context_window 失败，使用 fallback: {self.context_window}")
        else:
            logger.info(f"[LLM] LM Studio 未返回当前模型的 context_window，使用 fallback: {self.context_window}")

    def _find_context_window(self, models: List[Dict], target_model: str = None) -> Optional[int]:
        """从模型列表中查找目标模型的 context_window。"""
        if not models:
            return None
        target_model = target_model or self.model

        def get_ctx(m: Dict) -> Optional[int]:
            for key in ('max_context_length', 'context_length', 'max_context', 'context_window', 'n_ctx'):
                val = m.get(key)
                if val is not None:
                    try:
                        return int(val)
                    except Exception:
                        pass
            meta = m.get('metadata') or m.get('architecture') or {}
            for key in ('max_context_length', 'context_length', 'max_context', 'context_window', 'n_ctx'):
                val = meta.get(key)
                if val is not None:
                    try:
                        return int(val)
                    except Exception:
                        pass
            return None

        # 1. 精确匹配
        for m in models:
            mid = m.get('id') or m.get('name') or m.get('model') or ''
            if mid == target_model:
                ctx = get_ctx(m)
                if ctx:
                    return ctx

        # 2. 包含匹配（互相包含）
        model_lower = target_model.lower().replace('@', '-').replace('_', '-')
        for m in models:
            mid = (m.get('id') or m.get('name') or m.get('model') or '').lower().replace('@', '-').replace('_', '-')
            if not mid:
                continue
            if model_lower in mid or mid in model_lower:
                ctx = get_ctx(m)
                if ctx:
                    return ctx

        # 3. 如果只有一个模型，直接使用
        if len(models) == 1:
            ctx = get_ctx(models[0])
            if ctx:
                return ctx

        return None

    def _warmup_model(self):
        """模型预热：发送一个极短请求，让 llama-server 完成首次推理准备。

        预热在后台线程执行，不阻塞客户端初始化；失败仅记录日志，不影响正常使用。
        配置项（config.py）：
          - LLM_WARMUP_ENABLED: 是否启用
          - LLM_WARMUP_MAX_TOKENS: 预热请求最大生成 token 数（默认 2）
          - LLM_WARMUP_PROMPT: 预热提示词（默认 "hi"）
        """
        prompt = getattr(cfg, "LLM_WARMUP_PROMPT", "hi")
        max_tokens = getattr(cfg, "LLM_WARMUP_MAX_TOKENS", 2)

        # 等待模型管理器完成模型加载（最多 60 秒）
        try:
            from model_manager import model_manager as mgr
            deadline = time.time() + 60
            while time.time() < deadline:
                if mgr.is_running:
                    break
                time.sleep(0.5)
            if not mgr.is_running:
                logger.info("[LLM warmup] 模型未加载，跳过预热")
                return
        except Exception as e:
            logger.debug(f"[LLM warmup] 检查模型状态失败: {e}")

        _start = time.time()
        try:
            self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.0,
                timeout=self.timeout,
                extra_body=self._get_extra_body(),
            )
            logger.info(f"[LLM warmup] 预热完成，耗时 {time.time() - _start:.2f}s")
        except Exception as e:
            logger.warning(
                f"[LLM warmup] 预热失败（不影响正常使用）: {type(e).__name__}: {str(e)[:200]}"
            )

    def get_context_window(self) -> int:
        """返回当前上下文窗口长度。"""
        return self.context_window

    def get_last_token_usage(self) -> Dict[str, int]:
        """返回最近一次调用的 token 使用情况。"""
        return {
            "prompt_tokens": self.last_prompt_tokens,
            "completion_tokens": self.last_completion_tokens,
            "total_tokens": self.last_total_tokens,
        }

    def _get_extra_body(self) -> Optional[dict]:
        """返回 extra_body，强制关闭 qwen3.x 思考模式。

        实测：qwen3.6@iq4_xs 在 LM Studio 中若按模型默认开启 thinking，
        首 token 延迟会从 <1s 增加到 10~30s，生成速度从 80+ tok/s 跌到 <1 tok/s。
        因此无论配置如何，始终显式传 {"enable_thinking": False}。
        """
        return {"enable_thinking": False}

    # ============================================
    # 非流式对话
    # ============================================
    def chat(self, messages: List[Dict], temperature: Optional[float] = None,
             max_tokens: Optional[int] = None) -> Dict[str, Any]:
        """非流式对话

        Args:
            messages: 完整的 messages 列表（含 system + 历史 + 当前用户消息）
            temperature: 覆盖默认温度
            max_tokens: 覆盖默认 max_tokens

        Returns:
            {
                "full_response": str,   # 模型原始 content
                "thinking": str,        # 思考内容
                "reply": str,           # 实际回复
                "usage": {prompt_tokens, completion_tokens, total_tokens},
            }
        """
        # 上下文压缩
        messages, _ = _compress_messages(messages, self.context_window)

        logger.info(f"[LLM chat] 模型={self.model}, 消息数 {len(messages)}")
        _t_start = time.time()
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                timeout=self.timeout,
                extra_body=self._get_extra_body(),
            )
            _elapsed = time.time() - _t_start
            logger.info(f"[LLM chat] 模型返回成功，耗时 {_elapsed:.2f}s")

            # 记录真实 token usage
            usage = getattr(response, 'usage', None)
            if usage:
                self.last_prompt_tokens = usage.prompt_tokens or 0
                self.last_completion_tokens = usage.completion_tokens or 0
                self.last_total_tokens = usage.total_tokens or 0
                logger.info(
                    f"[LLM chat] 真实 token: prompt={self.last_prompt_tokens}, "
                    f"completion={self.last_completion_tokens}, total={self.last_total_tokens}"
                )

            # 记录 Token 速度（非流式）
            _token_tracker.record_call(
                model=self.model,
                prompt_tokens=self.last_prompt_tokens,
                completion_tokens=self.last_completion_tokens,
                elapsed_sec=_elapsed,
            )

            message = response.choices[0].message
            assistant_message = message.content or ""
            reasoning_content = getattr(message, "reasoning_content", None)
            thinking, reply = parse_thinking_content(assistant_message, reasoning_content)

            return {
                "full_response": assistant_message,
                "thinking": thinking,
                "reply": reply,
                "usage": {
                    "prompt_tokens": self.last_prompt_tokens,
                    "completion_tokens": self.last_completion_tokens,
                    "total_tokens": self.last_total_tokens,
                },
            }
        except Exception as e:
            # 检测模型未加载错误（400 BadRequest），自动重载模型并重试一次
            if self._is_model_not_loaded_error(e):
                logger.warning(f"[LLM chat] 检测到模型未加载，自动重载后重试: {str(e)[:200]}")
                if self._auto_reload_model():
                    # 重载成功，重试一次
                    try:
                        response = self.client.chat.completions.create(
                            model=self.model,
                            messages=messages,
                            temperature=temperature if temperature is not None else self.temperature,
                            max_tokens=max_tokens or self.max_tokens,
                            timeout=self.timeout,
                            extra_body=self._get_extra_body(),
                        )
                        _elapsed = time.time() - _t_start
                        logger.info(f"[LLM chat] 重试成功，耗时 {_elapsed:.2f}s")
                        # ... 以下与正常路径相同
                        usage = getattr(response, 'usage', None)
                        if usage:
                            self.last_prompt_tokens = usage.prompt_tokens or 0
                            self.last_completion_tokens = usage.completion_tokens or 0
                            self.last_total_tokens = usage.total_tokens or 0
                        message = response.choices[0].message
                        assistant_message = message.content or ""
                        reasoning_content = getattr(message, "reasoning_content", None)
                        thinking, reply = parse_thinking_content(assistant_message, reasoning_content)
                        return {
                            "full_response": assistant_message,
                            "thinking": thinking,
                            "reply": reply,
                            "usage": {
                                "prompt_tokens": self.last_prompt_tokens,
                                "completion_tokens": self.last_completion_tokens,
                                "total_tokens": self.last_total_tokens,
                            },
                        }
                    except Exception as retry_err:
                        logger.error(f"[LLM chat] 重试仍失败: {type(retry_err).__name__}: {retry_err}")
                        raise RuntimeError(f"LM Studio error (重试后仍失败): {retry_err}")

            logger.error(f"[LLM chat] 模型调用失败: {type(e).__name__}: {str(e)}")
            degradation_manager.report_degradation(
                "LLM", DegradationLevel.CRITICAL,
                f"模型调用失败: {type(e).__name__}: {str(e)[:100]}",
                "对话功能暂时不可用，请检查 LM Studio 是否正常运行",
            )
            raise RuntimeError(f"LM Studio error: {str(e)}")

    def _is_model_not_loaded_error(self, e: Exception) -> bool:
        """检测异常是否是模型未加载/崩溃/连接失败导致的错误

        覆盖以下错误模式：
        - 模型未加载：failed to load model / model not loaded / 400 + model
        - 引擎协议错误：engine protocol predict request failed / engine protocol startup was aborted
        - 连接失败（llama-server 崩溃）：fetch failed / connection error /
          connection refused / connection reset / max retries exceeded /
          read timeout / remote disconnected
        """
        err_str = str(e).lower()
        # 模型未加载/崩溃
        if ("failed to load model" in err_str or
            "engine protocol startup was aborted" in err_str or
            "model not loaded" in err_str or
            ("400" in err_str and "model" in err_str)):
            return True
        # 引擎协议预测失败（llama-server 内部 fetch 失败）
        if "engine protocol predict request failed" in err_str:
            return True
        # 连接类错误（llama-server 进程崩溃或不响应）
        connection_error_keywords = [
            "fetch failed",
            "connection error",
            "connection refused",
            "connection reset",
            "max retries exceeded",
            "read timeout",
            "remote disconnected",
            "connectionabortederror",
            "connectionreseterror",
        ]
        for kw in connection_error_keywords:
            if kw in err_str:
                return True
        return False

    def _auto_reload_model(self) -> bool:
        """自动重载当前模型（通过 model_manager 单例）

        Returns:
            重载是否成功
        """
        try:
            from model_manager import model_manager as mgr
            model_name = cfg.DEFAULT_MODEL
            logger.info(f"[LLM] 自动重载模型: {model_name}")
            result = mgr.load_model(model_name)
            success = result.get("success", False)
            if success:
                logger.info(f"[LLM] 模型重载成功: {model_name}")
                degradation_manager.report_recovery("LLM")
            else:
                logger.error(f"[LLM] 模型重载失败: {result.get('error', '未知错误')}")
            return success
        except Exception as reload_err:
            logger.error(f"[LLM] 自动重载模型异常: {type(reload_err).__name__}: {reload_err}")
            return False

    # ============================================
    # 流式对话
    # ============================================
    def chat_stream(self, messages: List[Dict], temperature: Optional[float] = None,
                    max_tokens: Optional[int] = None) -> Iterator[Dict[str, str]]:
        """流式对话生成器。

        逐步 yield 事件字典：
            {"type": "thinking_chunk", "content": "..."}
            {"type": "reply_chunk", "content": "..."}
            {"type": "usage", "prompt_tokens": ..., "completion_tokens": ..., "total_tokens": ...}
        """
        messages, _ = _compress_messages(messages, self.context_window)
        logger.info(f"[LLM stream] 模型={self.model}, 消息数 {len(messages)}")
        _t_start = time.time()
        stream_id = _token_tracker.start_stream(self.model)
        full_response = ""
        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature if temperature is not None else self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=True,
                timeout=self.timeout,
                extra_body=self._get_extra_body(),
                stream_options={"include_usage": True},
            )
            for chunk in stream:
                # include_usage 会在最后一个 chunk 返回整体 usage
                usage = getattr(chunk, 'usage', None)
                if usage:
                    self.last_prompt_tokens = usage.prompt_tokens or 0
                    self.last_completion_tokens = usage.completion_tokens or 0
                    self.last_total_tokens = usage.total_tokens or 0
                    logger.info(
                        f"[LLM stream] 真实 token: prompt={self.last_prompt_tokens}, "
                        f"completion={self.last_completion_tokens}, total={self.last_total_tokens}"
                    )
                    _token_tracker.end_stream(
                        stream_id=stream_id,
                        model=self.model,
                        prompt_tokens=self.last_prompt_tokens,
                        completion_tokens=self.last_completion_tokens,
                        elapsed_sec=time.time() - _t_start,
                    )
                    yield {
                        "type": "usage",
                        "prompt_tokens": self.last_prompt_tokens,
                        "completion_tokens": self.last_completion_tokens,
                        "total_tokens": self.last_total_tokens,
                    }
                    continue
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                reasoning = getattr(delta, "reasoning_content", None)
                content = delta.content or ""

                if reasoning:
                    _token_tracker.progress_stream(stream_id, delta_tokens=1)
                    yield {"type": "thinking_chunk", "content": reasoning}

                if content:
                    full_response += content
                    _token_tracker.progress_stream(stream_id, delta_tokens=1)
                    yield {"type": "reply_chunk", "content": content}

            # 兜底：如果 LM Studio 没有返回 usage chunk，用估计值结束流
            if stream_id in _token_tracker._active_streams:
                estimated_completion = max(1, len(full_response) // 4)
                _token_tracker.end_stream(
                    stream_id=stream_id,
                    model=self.model,
                    prompt_tokens=self.last_prompt_tokens,
                    completion_tokens=self.last_completion_tokens or estimated_completion,
                    elapsed_sec=time.time() - _t_start,
                )

            _elapsed = time.time() - _t_start
            logger.info(f"[LLM stream] 流式完成，耗时 {_elapsed:.2f}s, 回复长度 {len(full_response)}")
        except Exception as e:
            _token_tracker.end_stream(
                stream_id=stream_id,
                model=self.model,
                prompt_tokens=self.last_prompt_tokens,
                completion_tokens=self.last_completion_tokens,
                elapsed_sec=time.time() - _t_start,
            )
            # 检测模型未加载错误（400 BadRequest），自动重载模型并重试一次
            if self._is_model_not_loaded_error(e):
                logger.warning(f"[LLM stream] 检测到模型未加载，自动重载后重试: {str(e)[:200]}")
                if self._auto_reload_model():
                    # 重载成功，重试一次（重新创建生成器）
                    logger.info(f"[LLM stream] 模型重载成功，重试流式请求")
                    # 递归调用自身（只重试一次，因为 _auto_reload_model 失败不会走到这里）
                    yield from self.chat_stream(messages, temperature, max_tokens)
                    return

            logger.error(f"[LLM stream] 模型调用失败: {type(e).__name__}: {str(e)}")
            degradation_manager.report_degradation(
                "LLM", DegradationLevel.CRITICAL,
                f"模型调用失败: {type(e).__name__}: {str(e)[:100]}",
                "对话功能暂时不可用，请检查 LM Studio 是否正常运行",
            )
            raise RuntimeError(f"LM Studio error: {str(e)}")

    # ============================================
    # 带工具调用的对话循环
    # ============================================
    def chat_with_tools_iter(
        self,
        messages: List[Dict],
        tools: List[Dict],
        tool_executor,
        max_steps: int = 1000,
    ) -> Iterator[Dict]:
        """带工具调用的对话生成器（流式），逐步 yield 事件供 SSE 推送。

        Args:
            messages: 完整 messages 列表（含 system + 历史 + 当前用户消息）
            tools: OpenAI function 工具定义列表
            tool_executor: 回调函数 (name, args) -> result_dict
            max_steps: 最大工具调用轮次（默认 1000，实际等同于不限制，仅作为死循环兜底）

        Yields:
            {"type": "thinking_chunk", "content": "..."}    思考文本片段（流式）
            {"type": "reply_chunk", "content": "..."}       回复文本片段（流式）
            {"type": "thinking", "content": "..."}          思考完整文本（一轮结束时）
            {"type": "tool_start", "name": "...", "args": {...}}
            {"type": "tool_result", "name": "...", "result": {...}}
            {"type": "reply", "content": "..."}            最终完整回复
            {"type": "done", "actions": [...]}
            {"type": "error", "message": "..."}
        """
        tool_max_tokens = max(self.max_tokens, 4096)
        # 工具调用路径常带多模态截图，推理耗时显著增加
        tool_call_timeout = max(self.timeout, 600.0)

        # 上下文压缩
        messages, _ = _compress_messages(messages, self.context_window)

        actions = []
        final_reply = ""
        all_thinking_parts = []  # 每轮的完整思考文本，多轮之间用分隔符连接

        try:
            for step in range(max_steps):
                logger.info(f"[LLM tools] 第 {step + 1}/{max_steps} 轮，准备流式调用主模型...")
                _step_t_start = time.time()
                stream_id = _token_tracker.start_stream(self.model)

                # 带重试的 LLM 流式调用（最多 2 次重试，处理 fetch failed / 连接错误）
                response = None
                for _retry in range(3):
                    try:
                        response = self.client.chat.completions.create(
                            model=self.model,
                            messages=messages,
                            tools=tools,
                            tool_choice="auto",
                            temperature=self.temperature,
                            max_tokens=tool_max_tokens,
                            timeout=tool_call_timeout,
                            stream=True,
                            extra_body=self._get_extra_body(),
                            stream_options={"include_usage": True},
                        )
                        break  # 创建成功，跳出重试
                    except Exception as create_err:
                        if self._is_model_not_loaded_error(create_err) and _retry < 2:
                            logger.warning(
                                f"[LLM tools] 流式调用创建失败（第 {_retry + 1}/3 次），"
                                f"自动重载模型后重试: {type(create_err).__name__}: {str(create_err)[:200]}"
                            )
                            # 结束当前 stream_id 的 token 跟踪
                            _token_tracker.end_stream(
                                stream_id=stream_id,
                                model=self.model,
                                prompt_tokens=self.last_prompt_tokens,
                                completion_tokens=self.last_completion_tokens,
                                elapsed_sec=time.time() - _step_t_start,
                            )
                            # 自动重载模型
                            self._auto_reload_model()
                            # 指数退避等待
                            wait_sec = (_retry + 1) * 3  # 3s, 6s
                            logger.info(f"[LLM tools] 等待 {wait_sec}s 后重试...")
                            time.sleep(wait_sec)
                            # 重新开始 stream 跟踪
                            _step_t_start = time.time()
                            stream_id = _token_tracker.start_stream(self.model)
                        else:
                            raise  # 非连接错误或重试次数用尽，抛出

                if response is None:
                    raise RuntimeError("LLM 流式调用创建失败，重试 3 次后仍不可用")

                # 流式累积器
                parser = StreamThinkParser()
                content_chunks: List[str] = []
                reasoning_chunks: List[str] = []
                tool_calls_acc: Dict[int, Dict[str, str]] = {}
                step_usage_reported = False

                # 流式接收 chunk，处理 mid-stream 连接错误（llama-server 崩溃）
                try:
                    for chunk in response:
                        usage = getattr(chunk, 'usage', None)
                        if usage:
                            self.last_prompt_tokens = usage.prompt_tokens or 0
                            self.last_completion_tokens = usage.completion_tokens or 0
                            self.last_total_tokens = usage.total_tokens or 0
                            step_usage_reported = True
                            _token_tracker.end_stream(
                                stream_id=stream_id,
                                model=self.model,
                                prompt_tokens=self.last_prompt_tokens,
                                completion_tokens=self.last_completion_tokens,
                                elapsed_sec=time.time() - _step_t_start,
                            )
                            continue
                        if not chunk.choices:
                            continue
                        delta = chunk.choices[0].delta

                        # 处理 reasoning_content
                        reasoning = getattr(delta, "reasoning_content", None)
                        if reasoning:
                            reasoning_chunks.append(reasoning)
                            _token_tracker.progress_stream(stream_id, delta_tokens=1)
                            yield {"type": "thinking_chunk", "content": reasoning}

                        # 流式推送 content（可能含 <LM_THINK> 标签，回退兼容）
                        if delta and delta.content:
                            content_chunks.append(delta.content)
                            _token_tracker.progress_stream(stream_id, delta_tokens=1)
                            think_part, reply_part = parser.feed(delta.content)
                            if think_part:
                                yield {"type": "thinking_chunk", "content": think_part}
                            if reply_part:
                                yield {"type": "reply_chunk", "content": reply_part}

                        # 累积 tool_calls delta
                        if delta and delta.tool_calls:
                            for tc_delta in delta.tool_calls:
                                idx = tc_delta.index
                                if idx not in tool_calls_acc:
                                    tool_calls_acc[idx] = {"id": "", "name": "", "arguments": ""}
                                if tc_delta.id:
                                    tool_calls_acc[idx]["id"] = tc_delta.id
                                if tc_delta.function:
                                    if tc_delta.function.name:
                                        tool_calls_acc[idx]["name"] += tc_delta.function.name
                                    if tc_delta.function.arguments:
                                        tool_calls_acc[idx]["arguments"] += tc_delta.function.arguments
                except Exception as stream_err:
                    # mid-stream 错误：llama-server 在推理过程中崩溃
                    logger.error(
                        f"[LLM tools] 流式接收中途异常: {type(stream_err).__name__}: {str(stream_err)[:200]}"
                    )
                    # 结束当前 stream_id 的 token 跟踪
                    if stream_id in _token_tracker._active_streams:
                        _token_tracker.end_stream(
                            stream_id=stream_id,
                            model=self.model,
                            prompt_tokens=self.last_prompt_tokens,
                            completion_tokens=self.last_completion_tokens,
                            elapsed_sec=time.time() - _step_t_start,
                        )
                    # 如果是连接类错误，自动重载模型（为下一轮做准备）
                    if self._is_model_not_loaded_error(stream_err):
                        logger.warning("[LLM tools] 检测到连接错误，自动重载模型...")
                        self._auto_reload_model()
                    # 如果已收到部分内容，将其视为截断的回复继续处理
                    if not content_chunks and not reasoning_chunks and not tool_calls_acc:
                        # 完全没有收到任何内容，无法继续
                        raise
                    logger.warning(
                        f"[LLM tools] 使用已收到的部分内容继续（content={len(content_chunks)}字, "
                        f"reasoning={len(reasoning_chunks)}字, tool_calls={len(tool_calls_acc)}）"
                    )

                # flush 残留缓冲
                think_part, reply_part = parser.flush()
                if think_part:
                    yield {"type": "thinking_chunk", "content": think_part}
                if reply_part:
                    yield {"type": "reply_chunk", "content": reply_part}

                # 兜底结束 token 流
                if stream_id in _token_tracker._active_streams:
                    estimated_completion = max(1, len("".join(content_chunks)) // 4)
                    _token_tracker.end_stream(
                        stream_id=stream_id,
                        model=self.model,
                        prompt_tokens=self.last_prompt_tokens,
                        completion_tokens=self.last_completion_tokens or estimated_completion,
                        elapsed_sec=time.time() - _step_t_start,
                    )

                full_content = "".join(content_chunks)
                reasoning_text = "".join(reasoning_chunks).strip()
                # 优先使用独立的 reasoning_content
                thinking_text = reasoning_text or parser.thinking.strip()
                reply_text = parser.reply.strip()
                logger.info(
                    f"[LLM tools] 流式完成: reasoning={len(reasoning_text)}字, "
                    f"thinking={len(thinking_text)}字, reply={len(reply_text)}字, "
                    f"tool_calls={len(tool_calls_acc)}"
                )

                # 推送完整思考文本
                if thinking_text:
                    all_thinking_parts.append(thinking_text)
                    yield {
                        "type": "thinking",
                        "content": "\n\n---\n\n".join(all_thinking_parts),
                    }

                # 组装 tool_calls 列表
                tc_list = [tool_calls_acc[k] for k in sorted(tool_calls_acc.keys())]

                if not tc_list:
                    # 没有工具调用 → 最终回复
                    final_reply = reply_text or full_content
                    yield {"type": "reply", "content": final_reply}
                    yield {"type": "done", "actions": actions}
                    return

                # 有工具调用 → 把 assistant 消息加入上下文
                assistant_msg = {"role": "assistant", "content": full_content or ""}
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]},
                    }
                    for tc in tc_list
                ]
                messages.append(assistant_msg)

                # 逐个执行工具
                for tc in tc_list:
                    raw_name = tc["name"]
                    # 规范化工具名：处理别名、大小写、下划线/连字符变体，
                    # 确保模型输出的近似工具名也能被正确识别并透传子事件。
                    try:
                        name = normalize_tool_name(raw_name)
                    except Exception as e:
                        logger.warning(
                            f"[LLM tools] 工具名规范化失败，使用原名 {raw_name!r}: "
                            f"{type(e).__name__}: {e}"
                        )
                        name = raw_name

                    if name != raw_name:
                        logger.info(f"[LLM tools] 工具名规范化: {raw_name!r} → {name!r}")

                    try:
                        args = json.loads(tc["arguments"]) if tc["arguments"] else {}
                    except json.JSONDecodeError:
                        args = {"_raw": tc["arguments"]}

                    yield {"type": "tool_start", "name": name, "args": args}
                    logger.info(f"[LLM tools] 执行工具: {name}({args})")

                    # 对于复杂模型工具（deep_search / claude_code / execute_action），
                    # 提供子事件回调，使其内部思考、子工具调用、回复能透传到主对话。
                    sub_events: List[Dict[str, Any]] = []
                    sub_event_lock = threading.Lock()

                    def sub_event_handler(event: Dict[str, Any]) -> None:
                        with sub_event_lock:
                            sub_events.append(event)

                    call_args = (name, args)
                    if name in _SUB_EVENT_TOOLS:
                        call_args = (name, args, sub_event_handler)

                    try:
                        if name in _SUB_EVENT_TOOLS:
                            # 复杂工具可能长时间运行（深度搜索、GUI 自动化等），
                            # 在独立线程中执行，并实时轮询子事件，避免阻塞事件循环
                            # 并实现子事件流式输出。
                            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                                future = executor.submit(tool_executor, *call_args)
                                while not future.done():
                                    while True:
                                        with sub_event_lock:
                                            if not sub_events:
                                                break
                                            ev = sub_events.pop(0)
                                        yield {"type": "sub_event", "parent_tool": name, "event": ev}
                                    time.sleep(0.02)
                                result = future.result()
                            # 排空剩余子事件
                            while True:
                                with sub_event_lock:
                                    if not sub_events:
                                        break
                                    ev = sub_events.pop(0)
                                yield {"type": "sub_event", "parent_tool": name, "event": ev}
                        else:
                            result = tool_executor(*call_args)
                    except Exception as e:
                        logger.error(
                            f"[LLM tools] 工具 {name} 执行失败: {type(e).__name__}: {str(e)}"
                        )
                        result = {"error": f"{type(e).__name__}: {str(e)}"}

                    logger.info(f"[LLM tools] 工具 {name} 执行完成")
                    yield {
                        "type": "tool_result",
                        "name": name,
                        "result": self._trim_result_for_llm(result),
                    }
                    actions.append({"tool": name, "args": args, "result": result})

                    # 把工具结果加入上下文
                    if name == "screenshot" and isinstance(result, dict) and "image_base64" in result:
                        # 非视觉模型无法看图，只保留文字尺寸信息
                        tool_content_str = (
                            f"截图已完成。尺寸 {result.get('image_width')}x{result.get('image_height')}，"
                            f"原屏 {result.get('screen_width')}x{result.get('screen_height')}，"
                            f"scale={result.get('scale')}。"
                        )
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": tool_content_str,
                        })
                    elif name == "load_skill":
                        # load_skill 返回技能文件的完整内容，不截断
                        if isinstance(result, dict) and result.get("content"):
                            skill_content = result["content"]
                            skill_name = result.get("skill", "")
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": (
                                    f"已加载技能 [{skill_name}]，以下是完整内容：\n\n"
                                    f"{skill_content}\n\n请按上述技能说明中的规则执行任务。"
                                ),
                            })
                        else:
                            messages.append({
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": json.dumps(result, ensure_ascii=False),
                            })
                    elif name == "execute_action":
                        summary = {
                            "executed": result.get("executed", False) if isinstance(result, dict) else False,
                            "finished": result.get("finished", False) if isinstance(result, dict) else False,
                            "thought": (result.get("thought", "") if isinstance(result, dict) else "")[:500],
                            "actions": [
                                {
                                    "action_type": a.get("action_type"),
                                    "action_inputs": a.get("action_inputs"),
                                    "executed": a.get("executed"),
                                    "error": a.get("error"),
                                }
                                for a in (result.get("actions", []) if isinstance(result, dict) else [])
                            ],
                            "error": result.get("error") if isinstance(result, dict) else None,
                            "raw_output": (result.get("raw_output", "") if isinstance(result, dict) else "")[:800],
                        }
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(summary, ensure_ascii=False),
                        })
                    elif name == "execute_command":
                        stdout = result.get("stdout", "") if isinstance(result, dict) else ""
                        stderr = result.get("stderr", "") if isinstance(result, dict) else ""
                        summary = {
                            "command": result.get("command", "") if isinstance(result, dict) else "",
                            "shell": result.get("shell", "cmd") if isinstance(result, dict) else "cmd",
                            "returncode": result.get("returncode") if isinstance(result, dict) else None,
                            "success": result.get("success", False) if isinstance(result, dict) else False,
                            "stdout": stdout[:2000],
                            "stderr": stderr[:500],
                            "truncated": result.get("truncated", False) if isinstance(result, dict) else False,
                            "error": result.get("error") if isinstance(result, dict) else None,
                            "blocked": result.get("blocked", False) if isinstance(result, dict) else False,
                            "timeout": result.get("timeout", False) if isinstance(result, dict) else False,
                        }
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(summary, ensure_ascii=False),
                        })
                    elif name == "claude_code":
                        # Claude Code 结果可能很长，提取关键字段并允许更长的结果文本
                        if isinstance(result, dict):
                            result_text = result.get("result", "")
                            summary = {
                                "action": result.get("action", ""),
                                "session_id": result.get("session_id", ""),
                                "project_path": result.get("project_path", ""),
                                "success": result.get("success", False),
                                "partial": result.get("partial", False),
                                "subtype": result.get("subtype", ""),
                                "num_turns": result.get("num_turns", 0),
                                "duration_ms": result.get("duration_ms", 0),
                                "result": result_text[:6000],
                                "result_truncated": len(result_text) > 6000,
                                "errors": result.get("errors", []),
                                "error": result.get("error"),
                            }
                        else:
                            summary = {"error": str(result)[:2000]}
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": json.dumps(summary, ensure_ascii=False),
                        })
                    else:
                        tool_content = json.dumps(result, ensure_ascii=False)[:2000]
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc["id"],
                            "content": tool_content,
                        })

            # 达到最大步数仍未结束（仅作为死循环兜底，正常使用不会触发）
            final_reply = "主人，Crowl操作了好多步还在继续呢…任务比较复杂，已经自动停止啦～"
            logger.warning(f"[LLM tools] 达到兜底步数 {max_steps}，结束循环")
            yield {"type": "reply", "content": final_reply}
            yield {"type": "done", "actions": actions}

        except Exception as e:
            logger.error(f"[LLM tools] 工具调用循环失败: {type(e).__name__}: {str(e)}")
            final_reply = (
                f"主人，Crowl在操作桌面时遇到了问题：{str(e)}。"
                f"可以稍后再试一次，或者换个更具体的指令～"
            )
            yield {
                "type": "thinking_chunk",
                "content": f"\n[系统提示] 操作过程中遇到异常：{type(e).__name__}: {str(e)}，已停止后续工具调用。",
            }
            yield {"type": "reply", "content": final_reply}
            yield {"type": "done", "actions": actions}

    def _trim_result_for_llm(self, result: Any) -> Any:
        """把工具结果中过大的字段（如截图 base64）截断，避免日志过大。"""
        if isinstance(result, dict) and "image_base64" in result:
            trimmed = {k: v for k, v in result.items() if k != "image_base64"}
            trimmed["image_base64"] = f"<{len(result['image_base64'])} chars>"
            return trimmed
        return result


# 全局单例（首次访问时初始化）
_client_instance: Optional[LMStudioClient] = None


def get_llm_client() -> LMStudioClient:
    """获取 LM Studio 客户端单例。

    首次调用时初始化；如果 LM Studio 不可用，会延迟到首次实际请求时才报错。
    """
    global _client_instance
    if _client_instance is None:
        _client_instance = LMStudioClient()
    return _client_instance
