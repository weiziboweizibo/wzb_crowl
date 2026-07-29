"""子事件流式透传单元测试

验证：当工具调用循环执行 deep_search / claude_code / execute_action 等复杂工具时，
子事件（thinking / tool_start / tool_result / reply）应该在工具执行期间实时 yield 出来，
而不是等工具完全结束后才一次性返回。

运行：
    cd server/backend
    python tests/test_sub_event_streaming.py
"""
import sys
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))


def _make_simple_stream(content_chunks, tool_calls=None):
    """构造一个极简的 OpenAI 流对象。

    content_chunks: 文本片段列表（每个 chunk 一个对象）
    tool_calls: 可选的工具调用描述，结构为 {index: {"id": ..., "name": ..., "arguments": ...}}
                每个字段会分散到多个 chunk 中模拟流式 delta。
    """
    class _Delta:
        def __init__(self, content=None, reasoning_content=None, tool_calls=None):
            self.content = content
            self.reasoning_content = reasoning_content
            self.tool_calls = tool_calls

    class _Choice:
        def __init__(self, delta):
            self.delta = delta

    class _Chunk:
        def __init__(self, choices, usage=None):
            self.choices = choices
            self.usage = usage

    chunks = []
    for c in content_chunks:
        delta = _Delta(content=c)
        chunks.append(_Chunk([_Choice(delta)]))

    if tool_calls:
        # 把工具调用名和参数拆成多个 delta 以模拟真实流
        for idx, tc in tool_calls.items():
            # id
            chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
                'index': idx, 'id': tc['id'], 'function': type('F', (), {'name': '', 'arguments': ''})()
            })()]))]))
            # name
            chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
                'index': idx, 'id': '', 'function': type('F', (), {'name': tc['name'], 'arguments': ''})()
            })()]))]))
            # arguments
            chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
                'index': idx, 'id': '', 'function': type('F', (), {'name': '', 'arguments': tc['arguments']})()
            })()]))]))

    # 结束 usage
    chunks.append(_Chunk([], usage=type('U', (), {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15})()))
    return iter(chunks)


def test_sub_events_stream_before_tool_result():
    """测试：复杂工具执行期间子事件在 tool_result 之前 yield。"""
    from llm.client import LMStudioClient

    # 不调用 __init__，手动构造一个最小可用的 client 实例
    client = LMStudioClient.__new__(LMStudioClient)
    client.model = "qwen3.6"
    client.temperature = 0.7
    client.max_tokens = 2048
    client.timeout = 600.0
    client.context_window = 262144

    def _extra_body():
        return {"enable_thinking": True, "preserve_thinking": True}

    client._get_extra_body = _extra_body

    recorded_calls = []

    class _FakeCompletions:
        def create(self, **kwargs):
            recorded_calls.append(kwargs)
            return _make_simple_stream(
                content_chunks=["我来搜索一下。"],
                tool_calls={
                    0: {
                        "id": "call_deep_1",
                        "name": "deep_search",
                        "arguments": '{"query": "测试查询"}',
                    }
                },
            )

    class _FakeClient:
        def __init__(self):
            self.chat = type('Chat', (), {'completions': _FakeCompletions()})()

    client.client = _FakeClient()

    events = []

    def tool_executor(name, args, sub_event_handler=None):
        # 模拟耗时工具：依次产生子事件，最后返回结果
        if sub_event_handler:
            sub_event_handler({"type": "thinking", "content": "开始分析查询..."})
            time.sleep(0.05)
            sub_event_handler({"type": "tool_start", "name": "web_search", "args": {"query": "测试"}})
            time.sleep(0.05)
            sub_event_handler({"type": "tool_result", "name": "web_search", "result": {"result_count": 3}})
            time.sleep(0.05)
            sub_event_handler({"type": "reply", "content": "子模型最终摘要"})
        return {"ok": True, "report": "测试报告"}

    gen = client.chat_with_tools_iter(
        messages=[{"role": "system", "content": "system"}, {"role": "user", "content": "测"}],
        tools=[],
        tool_executor=tool_executor,
        max_steps=2,
    )

    for ev in gen:
        events.append(ev)

    # 提取事件类型序列
    seq = [ev.get("type") for ev in events]
    print("事件序列:", seq)

    # 必须有 tool_start, 多个 sub_event, 然后 tool_result, 然后 reply/done
    assert "tool_start" in seq, "缺少 tool_start"
    assert "sub_event" in seq, "缺少 sub_event"
    assert "tool_result" in seq, "缺少 tool_result"

    tool_start_idx = seq.index("tool_start")
    first_sub_idx = seq.index("sub_event")
    tool_result_idx = seq.index("tool_result")

    assert first_sub_idx > tool_start_idx, "sub_event 应在 tool_start 之后"
    assert first_sub_idx < tool_result_idx, "sub_event 应在 tool_result 之前（流式关键）"

    # 验证子事件内容完整
    sub_events = [ev["event"] for ev in events if ev.get("type") == "sub_event"]
    assert len(sub_events) >= 4, f"子事件数量不足: {len(sub_events)}"
    assert sub_events[0]["type"] == "thinking"
    assert sub_events[-1]["type"] == "reply"
    print("✓ 子事件流式透传顺序正确，数量:", len(sub_events))


def test_non_sub_event_tool_still_works():
    """测试：普通工具仍按原逻辑执行，不产生 sub_event。"""
    from llm.client import LMStudioClient

    client = LMStudioClient.__new__(LMStudioClient)
    client.model = "qwen3.6"
    client.temperature = 0.7
    client.max_tokens = 2048
    client.timeout = 600.0
    client.context_window = 262144
    client._get_extra_body = lambda: {}

    class _FakeCompletions:
        def create(self, **kwargs):
            return _make_simple_stream(
                content_chunks=["调用普通工具。"],
                tool_calls={
                    0: {
                        "id": "call_norm_1",
                        "name": "get_time",
                        "arguments": '{}',
                    }
                },
            )

    client.client = type('FC', (), {'chat': type('Chat', (), {'completions': _FakeCompletions()})()})()

    def tool_executor(name, args, sub_event_handler=None):
        assert sub_event_handler is None, "普通工具不应收到 sub_event_handler"
        return {"time": "2026-07-25 10:00:00"}

    events = list(client.chat_with_tools_iter(
        messages=[{"role": "system", "content": "system"}, {"role": "user", "content": "时间"}],
        tools=[],
        tool_executor=tool_executor,
        max_steps=2,
    ))
    seq = [ev.get("type") for ev in events]
    print("普通工具事件序列:", seq)
    assert "tool_start" in seq
    assert "tool_result" in seq
    assert "sub_event" not in seq
    print("✓ 普通工具路径未产生 sub_event")


def main():
    print("=" * 60)
    print("子事件流式透传单元测试")
    print("=" * 60)
    test_sub_events_stream_before_tool_result()
    test_non_sub_event_tool_still_works()
    print("=" * 60)
    print("全部通过")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
