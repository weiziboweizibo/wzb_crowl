"""流式思考内容解析器

支持两种思考分离格式：
  1. LM Studio / Qwen3 系列返回的独立 `reasoning_content` 字段
  2. content 中嵌入的 `<LM_THINK></LM_THINK>` 标签

使用状态机处理跨 chunk 的标签，保证流式输出时思考与回复正确分离。
"""
import re
from typing import Optional, Tuple

# 思考标签正则（用于一次性解析完整文本）
_THINK_PATTERN = re.compile(r'<LM_THINK>(.*?)</LM_THINK>', re.DOTALL)


def parse_thinking_content(text: str, reasoning_content: Optional[str] = None) -> Tuple[str, str]:
    """解析思考内容和实际回复（非流式）。

    优先级：
      1. LM Studio / Qwen3 返回的 reasoning_content 字段
      2. content 中的 `<LM_THINK>...</LM_THINK>` 标签

    Args:
        text: 模型返回的完整 content
        reasoning_content: 模型返回的独立思考字段（可选）

    Returns:
        (thinking, reply): 思考内容与回复内容
    """
    if reasoning_content:
        thinking = reasoning_content.strip()
    else:
        matches = _THINK_PATTERN.findall(text)
        thinking = matches[0].strip() if matches else ""
    # 移除 content 中的 <LM_THINK>...</LM_THINK> 标签，得到纯回复文本
    reply = _THINK_PATTERN.sub('', text).strip()
    return thinking, reply


class StreamThinkParser:
    """流式思考内容解析器（状态机）

    状态机：initial → thinking → replying

    标签常量（避免硬编码重复）：
        THINK_OPEN  = "<LM_THINK>"
        THINK_CLOSE = "</LM_THINK>"

    用法：
        parser = StreamThinkParser()
        for chunk in stream:
            thinking_part, reply_part = parser.feed(chunk_text, reasoning_text)
            if thinking_part: yield thinking event
            if reply_part: yield reply event
        thinking_part, reply_part = parser.flush()  # 处理剩余缓冲
    """

    # 标签常量（避免硬编码重复）
    THINK_OPEN = "<LM_THINK>"
    THINK_CLOSE = "</LM_THINK>"

    def __init__(self):
        """初始化状态机。"""
        # 状态机：initial → thinking → replying
        self.state = "initial"
        # 跨 chunk 的不完整标签缓冲
        self.pending = ""
        # 累积的完整思考文本
        self.thinking = ""
        # 累积的完整回复文本
        self.reply = ""

    def feed(self, text: str, reasoning: Optional[str] = None) -> Tuple[str, str]:
        """喂入一段文本和可选的 reasoning_content，返回 (thinking_part, reply_part)。

        Args:
            text: 本 chunk 的 content 文本
            reasoning: 本 chunk 的 reasoning_content（独立字段）

        Returns:
            (thinking_part, reply_part): 本 chunk 中应作为思考/回复输出的部分
        """
        out_thinking = ""
        out_reply = ""

        # 优先处理 reasoning_content（独立字段，不需要标签解析）
        if reasoning:
            out_thinking += reasoning
            self.thinking += reasoning

        if not text:
            return out_thinking, out_reply

        buf = self.pending + text
        self.pending = ""

        while buf:
            if self.state == "initial":
                if buf.startswith(self.THINK_OPEN):
                    buf = buf[len(self.THINK_OPEN):]
                    self.state = "thinking"
                elif len(buf) < len(self.THINK_OPEN) and self.THINK_OPEN.startswith(buf):
                    # 可能是 <LM_THINK> 标签的前缀
                    self.pending = buf
                    break
                else:
                    self.state = "replying"
                    continue  # 在 replying 状态重新处理 buf

            elif self.state == "thinking":
                idx = buf.find(self.THINK_CLOSE)
                if idx >= 0:
                    out_thinking += buf[:idx]
                    self.thinking += buf[:idx]
                    buf = buf[idx + len(self.THINK_CLOSE):]
                    self.state = "replying"
                else:
                    # 检查末尾是否有 </LM_THINK> 的部分前缀
                    partial = ""
                    for i in range(min(len(self.THINK_CLOSE), len(buf)), 0, -1):
                        if buf.endswith(self.THINK_CLOSE[:i]):
                            partial = buf[-i:]
                            break
                    if partial:
                        out_thinking += buf[:-len(partial)]
                        self.thinking += buf[:-len(partial)]
                        self.pending = partial
                    else:
                        out_thinking += buf
                        self.thinking += buf
                    break

            elif self.state == "replying":
                out_reply += buf
                self.reply += buf
                break

        return out_thinking, out_reply

    def flush(self) -> Tuple[str, str]:
        """流结束后调用，返回缓冲区中剩余的内容。

        Returns:
            (thinking_part, reply_part): 剩余的思考/回复内容
        """
        if not self.pending:
            return "", ""
        if self.state == "thinking":
            self.thinking += self.pending
            result = self.pending, ""
        else:
            self.reply += self.pending
            result = "", self.pending
        self.pending = ""
        return result
