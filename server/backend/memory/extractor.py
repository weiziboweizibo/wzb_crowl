"""记忆提取器：从对话中自动提取值得记忆的信息。

每轮对话完成后异步触发：
1. 使用 LLM 分析用户消息 + 助手回复
2. 提取值得记忆的事实、经历、偏好
3. 去重后存入向量数据库

设计要点：
- 后台线程执行，不阻塞对话响应
- 使用主模型（qwen3.6）提取，无需额外模型
- 提取失败不影响对话流程（静默降级）
- 带去重逻辑，避免重复存储相似记忆
"""
import threading
import json
import re
from typing import List, Dict, Optional

from safety import get_logger, degradation_manager

logger = get_logger("memory.extractor")


# 记忆提取提示词
EXTRACT_PROMPT = """你是记忆提取助手。请从以下对话中提取值得长期记忆的信息。

用户消息: {user_msg}
助手回复: {assistant_msg}

提取规则：
1. 只提取值得长期记忆的信息：
   - semantic: 用户透露的个人事实（姓名、职业、偏好、家庭、技能、 possessions 等）
   - episodic: 重要经历或事件
   - summary: 对话摘要（当对话包含重要决策或计划时）
2. 不要提取寒暄、问候、常识、闲聊
3. 每条记忆简洁、完整、独立（脱离上下文也能理解）
4. 如果对话很简单（如打招呼、简单问答），返回空数组 []
5. 重要性打分：0.3=一般，0.5=中等，0.8=重要，1.0=极重要

以纯 JSON 数组返回（不要 markdown 代码块，不要其他文字）：
[{{"content": "记忆内容", "type": "semantic", "importance": 0.5, "entities": ["相关实体"]}}]

如果没有值得记忆的信息，返回：[]"""


def _extract_sync(user_msg: str, assistant_msg: str, thinking: str = None) -> List[Dict]:
    """同步提取记忆（应在后台线程中调用）

    使用主模型（qwen3.6）分析对话，提取值得记忆的信息。

    Args:
        user_msg: 用户消息
        assistant_msg: 助手回复
        thinking: 助手思考过程（可选，用于辅助提取）

    Returns:
        记忆列表 [{content, type, importance, entities}, ...]
    """
    try:
        from llm.client import get_llm_client

        client = get_llm_client()
        prompt = EXTRACT_PROMPT.format(
            user_msg=user_msg[:3000],
            assistant_msg=assistant_msg[:3000],
        )
        messages = [{"role": "user", "content": prompt}]

        # 直接调用 OpenAI API，禁用思考模式（避免 max_tokens 被思考消耗完）
        # 尝试多种禁用思考的方式：
        # 1. chat_template_kwargs（llama-server 标准方式）
        # 2. 在用户消息末尾加 /no_think（Qwen3 chat template 指令）
        # 同时增大 max_tokens，即使思考模式未被禁用也有足够空间生成回复
        messages[-1]["content"] = messages[-1]["content"] + "\n/no_think"

        response = client.client.chat.completions.create(
            model=client.model,
            messages=messages,
            temperature=0.3,
            max_tokens=4096,
            timeout=300,  # 思考模式下 LLM 调用可能很慢（~120s），需要足够大的超时
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )

        choice = response.choices[0]
        msg = choice.message
        reply = msg.content or ""

        # 兜底：如果 content 为空，检查 reasoning_content（思考模式下内容可能在此）
        reasoning = getattr(msg, "reasoning_content", None) or ""
        if not reply and reasoning:
            logger.info(f"[Memory Extract] content 为空，使用 reasoning_content 兜底 (长度={len(reasoning)})")
            reply = reasoning

        # 调试日志：打印完整的 message 结构
        logger.info(
            f"[Memory Extract] LLM 回复: content_len={len(msg.content or '')}, "
            f"reasoning_len={len(reasoning)}, finish_reason={choice.finish_reason}, "
            f"content前200字: {(msg.content or '')[:200]}"
        )

        logger.info(f"[Memory Extract] LLM 原始回复长度={len(reply)}, 前200字: {reply[:200]}")

        if not reply:
            logger.warning("[Memory Extract] LLM 返回空内容")
            return []

        # 解析 JSON：尝试从回复中提取 JSON 数组
        # 模型可能包裹在 markdown 代码块中
        json_str = reply.strip()

        # 去除可能的 markdown 代码块包裹
        if json_str.startswith("```"):
            # 提取代码块内容
            lines = json_str.split("\n")
            json_lines = []
            in_block = False
            for line in lines:
                if line.strip().startswith("```"):
                    in_block = not in_block
                    continue
                if in_block:
                    json_lines.append(line)
            json_str = "\n".join(json_lines).strip()

        # 尝试直接解析
        try:
            memories = json.loads(json_str)
        except json.JSONDecodeError:
            # 尝试从文本中提取 JSON 数组
            json_match = re.search(r'\[.*\]', reply, re.DOTALL)
            if not json_match:
                logger.warning(f"[Memory Extract] 未找到 JSON 数组, reply={reply[:300]}")
                return []
            try:
                memories = json.loads(json_match.group())
            except json.JSONDecodeError as e:
                logger.warning(f"[Memory Extract] JSON 解析失败: {e}, reply={reply[:300]}")
                return []

        if not isinstance(memories, list):
            logger.debug(f"[Memory Extract] 返回非数组: {type(memories)}")
            return []

        # 验证并清洗每条记忆
        valid_memories = []
        for m in memories:
            if not isinstance(m, dict):
                continue
            content = str(m.get("content", "")).strip()
            if not content or len(content) < 5:
                continue
            mem_type = m.get("type", "episodic")
            if mem_type not in ("semantic", "episodic", "summary"):
                mem_type = "episodic"
            try:
                importance = float(m.get("importance", 0.5))
                importance = max(0.0, min(1.0, importance))
            except (TypeError, ValueError):
                importance = 0.5
            entities = m.get("entities", [])
            if not isinstance(entities, list):
                entities = [str(entities)] if entities else []
            valid_memories.append({
                "content": content,
                "type": mem_type,
                "importance": importance,
                "entities": entities,
            })

        logger.info(f"[Memory Extract] LLM 提取到 {len(valid_memories)} 条有效记忆")
        return valid_memories

    except Exception as e:
        logger.warning(f"[Memory Extract] 提取失败: {type(e).__name__}: {e}")
        return []


def _store_memories(memories: List[Dict]) -> int:
    """存储记忆到向量数据库（带去重）

    Args:
        memories: 记忆列表

    Returns:
        新增记忆数量
    """
    if not memories:
        return 0

    try:
        from .memory_manager import memory_manager

        if not memory_manager.enabled:
            return 0

        added = 0
        skipped = 0
        for m in memories:
            try:
                mid = memory_manager.deduplicated_add(
                    content=m["content"],
                    memory_type=m["type"],
                    entities=m.get("entities"),
                    importance=m.get("importance", 0.5),
                    source="auto_extract",
                )
                if mid:
                    added += 1
                    logger.info(
                        f"[Memory Extract] 新增记忆: type={m['type']}, "
                        f"importance={m.get('importance', 0.5)}, "
                        f"content={m['content'][:80]}..."
                    )
                else:
                    skipped += 1
            except Exception as e:
                logger.warning(f"[Memory Extract] 存储单条失败: {type(e).__name__}: {e}")

        logger.info(f"[Memory Extract] 存储完成: 新增={added}, 跳过(重复)={skipped}")
        return added

    except Exception as e:
        logger.error(f"[Memory Extract] 存储失败: {type(e).__name__}: {e}")
        return 0


def extract_and_store(user_msg: str, assistant_msg: str, thinking: str = None) -> int:
    """提取并存储记忆（同步，应在后台线程中调用）

    Args:
        user_msg: 用户消息
        assistant_msg: 助手回复
        thinking: 助手思考过程（可选）

    Returns:
        新增记忆数量
    """
    try:
        from .memory_manager import memory_manager

        if not memory_manager.enabled:
            logger.debug("[Memory Extract] 记忆系统未启用，跳过")
            return 0
    except Exception:
        return 0

    if not user_msg or not assistant_msg:
        logger.debug(f"[Memory Extract] 跳过: user_msg={bool(user_msg)}, assistant_msg={bool(assistant_msg)}")
        return 0

    # 太短的对话不值得提取（只看用户消息，助手回复可能只有思考）
    if len(user_msg) < 5:
        logger.debug(f"[Memory Extract] 用户消息太短({len(user_msg)}字)，跳过提取")
        return 0

    logger.info(
        f"[Memory Extract] 开始提取: user_msg={len(user_msg)}字, "
        f"assistant_msg={len(assistant_msg)}字"
    )

    memories = _extract_sync(user_msg, assistant_msg, thinking)
    added = _store_memories(memories)

    logger.info(
        f"[Memory Extract] 完成: 提取到 {len(memories)} 条，新增 {added} 条"
    )
    return added


def extract_and_store_async(user_msg: str, assistant_msg: str, thinking: str = None):
    """异步提取并存储记忆（在后台线程中执行，不阻塞对话）

    在 chat router 的对话完成后调用此函数，记忆提取在后台线程中执行，
    不影响对话响应速度。

    Args:
        user_msg: 用户消息
        assistant_msg: 助手回复
        thinking: 助手思考过程（可选）
    """
    try:
        from .memory_manager import memory_manager

        if not memory_manager.enabled:
            return
    except Exception:
        return

    if not user_msg or not assistant_msg:
        return

    # 太短的对话不值得提取（只看用户消息）
    if len(user_msg) < 5:
        return

    def _bg_task():
        try:
            extract_and_store(user_msg, assistant_msg, thinking)
        except Exception as e:
            logger.error(f"[Memory Extract] 后台任务异常: {type(e).__name__}: {e}")
            try:
                degradation_manager.report_issue(
                    "Memory",
                    f"记忆提取失败: {type(e).__name__}: {e}",
                )
            except Exception:
                pass

    thread = threading.Thread(target=_bg_task, daemon=True, name="memory-extractor")
    thread.start()
    logger.info(f"[Memory Extract] 后台提取任务已启动 (thread={thread.ident})")
