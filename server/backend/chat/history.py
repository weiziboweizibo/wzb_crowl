"""对话历史持久化（基于 PostgreSQL）

按 device_id 隔离不同客户端的对话历史。
当 PostgreSQL 不可用时（连接失败 / 断路器开路），自动降级到内存存储，
保证服务在数据库故障时仍能继续提供对话功能。
"""
import threading
import time
from collections import deque
from datetime import datetime
from typing import List, Dict, Any, Optional

from safety import get_logger
from storage import postgres

logger = get_logger("chat.history")

# 内存降级存储（按 device_id 隔离）
# 每个 device 维护一个 deque，最大保留 200 条
_memory_store: Dict[str, deque] = {}
_memory_store_lock = threading.Lock()
_MEMORY_MAX_PER_DEVICE = 200


def _now_ts() -> str:
    """返回当前时间的 'YYYY-MM-DD HH:MM:SS' 字符串"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _fallback_save(device_id: str, role: str, content: str,
                   thinking: Optional[str] = None,
                   tool_calls: Optional[List[Dict]] = None,
                   timeline: Optional[List[Dict]] = None,
                   images: Optional[List[Dict]] = None) -> None:
    """降级到内存存储。"""
    with _memory_store_lock:
        if device_id not in _memory_store:
            _memory_store[device_id] = deque(maxlen=_MEMORY_MAX_PER_DEVICE)
        _memory_store[device_id].append({
            "role": role,
            "content": content,
            "thinking": thinking,
            "tool_calls": tool_calls,
            "timeline": timeline,
            "images": images,
            "timestamp": int(time.time() * 1000),
            "timestamp_str": _now_ts(),
        })


def _fallback_get(device_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """从内存降级存储读取。"""
    with _memory_store_lock:
        if device_id not in _memory_store:
            return []
        items = list(_memory_store[device_id])
    # 转换为与 postgres 返回结构兼容的格式
    result = []
    for item in items[offset: offset + limit]:
        result.append({
            "id": 0,  # 内存存储无 id
            "role": item["role"],
            "content": item["content"],
            "thinking": item["thinking"],
            "tool_calls": item["tool_calls"],
            "timeline": item.get("timeline"),
            "images": item.get("images"),
            "tokens_used": None,
            "timestamp": item["timestamp"],
        })
    # 倒序（与 postgres 一致）
    result.reverse()
    return result


def _fallback_clear(device_id: str) -> int:
    """清空内存降级存储。"""
    with _memory_store_lock:
        if device_id not in _memory_store:
            return 0
        count = len(_memory_store[device_id])
        del _memory_store[device_id]
        return count


def save_message(
    device_id: str,
    role: str,
    content: str,
    thinking: Optional[str] = None,
    tool_calls: Optional[List[Dict]] = None,
    timeline: Optional[List[Dict]] = None,
    images: Optional[List[Dict]] = None,
    tokens_used: Optional[int] = None,
) -> Optional[int]:
    """保存一条对话消息。

    Args:
        device_id: 设备标识
        role: 消息角色（user / assistant / tool）
        content: 消息内容
        thinking: 思考内容（assistant 消息可选）
        tool_calls: 工具调用列表（assistant 消息可选）
        timeline: 按时间顺序的事件流（thinking/tool/reply 交错，保留真实顺序）
        images: 图片列表（user 消息可选）
        tokens_used: 该消息消耗的 token 数

    Returns:
        消息 ID（数据库写入成功时）；内存降级时返回 None
    """
    try:
        msg_id = postgres.save_chat_message(
            device_id=device_id,
            role=role,
            content=content,
            thinking=thinking,
            tool_calls=tool_calls,
            timeline=timeline,
            images=images,
            tokens_used=tokens_used,
        )
        logger.debug(
            f"保存消息: device={device_id}, role={role}, images={bool(images)}, "
            f"timeline={len(timeline) if timeline else 0}, id={msg_id}"
        )
        return msg_id
    except Exception as e:
        logger.warning(
            f"数据库保存消息失败，降级到内存存储: {type(e).__name__}: {e}"
        )
        _fallback_save(device_id, role, content, thinking, tool_calls, timeline, images)
        return None


def get_history(device_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """获取对话历史。

    Args:
        device_id: 设备标识
        limit: 最大返回条数
        offset: 偏移量

    Returns:
        消息列表，按时间倒序（最新在前）
    """
    try:
        messages = postgres.get_chat_history(device_id, limit=limit, offset=offset)
        logger.debug(f"获取对话历史: device={device_id}, count={len(messages)}")
        return messages
    except Exception as e:
        logger.warning(
            f"数据库读取历史失败，降级到内存存储: {type(e).__name__}: {e}"
        )
        return _fallback_get(device_id, limit=limit, offset=offset)


def clear_history(device_id: str) -> int:
    """清空指定设备的对话历史。

    Returns:
        被删除的消息条数
    """
    try:
        deleted = postgres.clear_chat_history(device_id)
        logger.info(f"清空对话历史: device={device_id}, deleted={deleted}")
        return deleted
    except Exception as e:
        logger.warning(
            f"数据库清空历史失败，降级到内存存储: {type(e).__name__}: {e}"
        )
        return _fallback_clear(device_id)


def build_messages_for_llm(
    device_id: str,
    user_message: str,
    system_prompt: str,
    images: Optional[List[Dict[str, Any]]] = None,
    history_limit: int = 30,
    timestamp: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """构建发给 LLM 的 messages 列表。

    包含：
      1. system 消息（系统提示词）
      2. 注入的记忆上下文（如果启用）
      3. 历史对话消息（按时间正序，content 前加时间戳）
      4. 当前用户消息（带时间戳，支持多模态图片）

    Args:
        device_id: 设备标识
        user_message: 当前用户消息文本
        system_prompt: 系统提示词
        images: 多模态图片列表 [{"mime": "image/png", "base64": "..."}]
        history_limit: 历史消息最大条数

    Returns:
        构建好的 messages 列表
    """
    from llm.client import _format_msg_for_llm

    messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]

    # 注入记忆上下文（如果启用）。为避免某些 chat template 不支持多个 system 消息，
    # 将记忆上下文合并到唯一的 system 消息中，确保 system 始终在最开头且唯一。
    try:
        from memory.memory_manager import memory_manager
        if memory_manager.enabled:
            memory_context = memory_manager.get_memory_context(user_message)
            if memory_context:
                messages[0]["content"] = f"{system_prompt}\n\n---\n\n## 记忆上下文\n\n{memory_context}"
    except Exception as e:
        logger.warning(f"记忆上下文注入失败: {type(e).__name__}: {e}")

    # 加载历史消息（数据库返回的是倒序，需要反转为正序）
    history = get_history(device_id, limit=history_limit)
    history.reverse()
    for msg in history:
        # 跳过 tool 角色消息（已包含在 assistant 的 tool_calls 中）
        if msg.get("role") == "tool":
            continue
        ts = msg.get("timestamp")
        # 把毫秒时间戳转换为可读字符串
        ts_str = ""
        if ts:
            try:
                ts_str = datetime.fromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                ts_str = str(ts)
        history_msg = {
            "role": msg["role"],
            "content": msg.get("content", ""),
            "timestamp": ts_str,
            "images": msg.get("images"),
        }
        messages.append(_format_msg_for_llm(history_msg))

    # 当前用户消息（带时间戳，优先使用客户端本地时间）
    user_ts = timestamp if timestamp else _now_ts()
    if images:
        # 多模态：构造 OpenAI content 数组格式
        content_parts: List[Dict[str, Any]] = [
            {"type": "text", "text": f"[{user_ts}] {user_message}"}
        ]
        for img in images:
            mime = img.get("mime", "image/png") if isinstance(img, dict) else "image/png"
            b64 = img.get("base64", "") if isinstance(img, dict) else str(img)
            if b64:
                # 去掉可能存在的 data URL 前缀
                if b64.startswith("data:"):
                    b64 = b64.split(",", 1)[1] if "," in b64 else ""
                if b64:
                    content_parts.append({
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"}
                    })
        messages.append({"role": "user", "content": content_parts})
    else:
        messages.append({"role": "user", "content": f"[{user_ts}] {user_message}"})

    return messages


def get_context_info(device_id: str, system_prompt: str) -> Dict[str, Any]:
    """获取当前 LLM 上下文信息：长度、占用率、压缩率等。

    Args:
        device_id: 设备标识
        system_prompt: 当前系统提示词

    Returns:
        上下文信息字典
    """
    from llm.client import (
        _estimate_message_tokens,
        calc_compression_preview,
        _format_msg_for_llm,
        get_llm_client,
    )

    raw_history = get_history(device_id, limit=200)
    raw_history.reverse()  # 转为正序

    try:
        context_window = get_llm_client().get_context_window()
    except Exception:
        context_window = 32768

    # system tokens
    system_tokens = max(1, len(system_prompt) // 4)

    # 构建 messages
    messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
    messages += [
        _format_msg_for_llm({
            "role": m["role"],
            "content": m.get("content", ""),
            "timestamp": str(m.get("timestamp", "")),
        })
        for m in raw_history
    ]

    original_tokens = system_tokens + sum(_estimate_message_tokens(m) for m in messages[1:])

    # 计算压缩预览
    compressed, compression_rate = calc_compression_preview(messages, context_window)
    compressed_tokens = sum(_estimate_message_tokens(m) for m in compressed)

    # 为前端展示构建消息列表
    messages_for_llm = []
    history_tokens = 0
    for msg in raw_history:
        content = msg.get("content", "")
        ts = msg.get("timestamp")
        ts_str = ""
        if ts:
            try:
                ts_str = datetime.fromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                ts_str = str(ts)
        if ts_str:
            content_for_est = f"[{ts_str}] {content}"
        else:
            content_for_est = content
        tokens = max(1, len(content_for_est) // 4)
        history_tokens += tokens
        messages_for_llm.append({
            "role": msg.get("role"),
            "content": content,
            "timestamp": ts_str,
            "estimated_tokens": tokens,
        })

    total_tokens = system_tokens + history_tokens
    usage_percent = round((total_tokens / context_window) * 100, 1) if context_window else 0
    compressed_usage_percent = round((compressed_tokens / context_window) * 100, 1) if context_window else 0

    return {
        "context_window": context_window,
        "system_tokens": system_tokens,
        "history_tokens": history_tokens,
        "total_tokens": total_tokens,
        "compressed_tokens": compressed_tokens,
        "usage_percent": usage_percent,
        "compressed_usage_percent": compressed_usage_percent,
        "compression_rate": round(compression_rate * 100, 1),
        "messages_count": len(raw_history),
        "system_prompt_preview": system_prompt[:500] + ("..." if len(system_prompt) > 500 else ""),
        "messages": messages_for_llm,
    }
