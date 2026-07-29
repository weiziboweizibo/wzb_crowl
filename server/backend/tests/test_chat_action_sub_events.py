"""chat/action 子事件流式 SSE 集成测试

用 TestClient 调用 /chat/action，mock LLM 客户端和 deep_search，
验证 SSE 事件序列中子事件（thinking/tool_start/tool_result/reply）
在 tool_result 之前流式出现，并被正确持久化到 timeline。

运行：
    cd server/backend
    python tests/test_chat_action_sub_events.py
"""
import sys
import json
import time
import threading
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))


# 构造一个极简的 OpenAI 流对象（模拟 LLM 返回 thinking + deep_search 工具调用）
def _make_tool_stream(content: str, tool_name: str, tool_args: dict):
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
    if content:
        for c in content:
            chunks.append(_Chunk([_Choice(_Delta(content=c))]))

    # 工具调用 id
    chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
        'index': 0, 'id': 'call_1', 'function': type('F', (), {'name': '', 'arguments': ''})()
    })()]))]))
    # 工具调用 name
    chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
        'index': 0, 'id': '', 'function': type('F', (), {'name': tool_name, 'arguments': ''})()
    })()]))]))
    # 工具调用 arguments
    args_json = json.dumps(tool_args, ensure_ascii=False)
    chunks.append(_Chunk([_Choice(_Delta(tool_calls=[type('T', (), {
        'index': 0, 'id': '', 'function': type('F', (), {'name': '', 'arguments': args_json})()
    })()]))]))

    # usage
    chunks.append(_Chunk([], usage=type('U', (), {
        'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15
    })()))
    return iter(chunks)


class _FakeLMStudioClient:
    """假 LLM 客户端：第一次调用返回 deep_search 工具调用，第二次返回最终回复。"""

    def __init__(self):
        self.call_count = 0
        self.model = "qwen3.6"
        self.temperature = 0.7
        self.max_tokens = 2048
        self.timeout = 600.0
        self.context_window = 262144

    def _get_extra_body(self):
        return {"enable_thinking": True, "preserve_thinking": True}

    def chat_with_tools_iter(self, messages, tools, tool_executor, max_steps=1000):
        self.call_count += 1
        if self.call_count == 1:
            # 第一轮：模型决定调用 deep_search
            for chunk in _make_tool_stream("我来深度搜索一下。", "deep_search", {"query": "测试查询"}):
                yield self._chunk_to_event(chunk)

            # 执行工具（模拟真实 client 为 sub_event 工具传入回调）
            yield {"type": "tool_start", "name": "deep_search", "args": {"query": "测试查询"}}
            collected_sub_events = []

            def sub_event_handler(event):
                collected_sub_events.append(event)

            result = tool_executor("deep_search", {"query": "测试查询"}, sub_event_handler)
            # 在 tool_result 之前透传子事件
            for sub in collected_sub_events:
                yield {"type": "sub_event", "parent_tool": "deep_search", "event": sub}
            yield {"type": "tool_result", "name": "deep_search", "result": result}

            # 第二轮：模型给出最终回复
            for chunk in _make_tool_stream("这是最终回复。", "", {}):
                yield self._chunk_to_event(chunk)
            yield {"type": "reply", "content": "这是最终回复。"}
            yield {"type": "done", "actions": []}
        else:
            # 备用路径
            yield {"type": "reply", "content": "备用回复。"}
            yield {"type": "done", "actions": []}

    def _chunk_to_event(self, chunk):
        from llm.stream_parser import StreamThinkParser
        parser = StreamThinkParser()
        if chunk.usage:
            return {"type": "usage", "prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}
        if not chunk.choices:
            return None
        delta = chunk.choices[0].delta
        content = delta.content or ""
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            return {"type": "thinking_chunk", "content": reasoning}
        if content:
            think_part, reply_part = parser.feed(content)
            if think_part:
                return {"type": "thinking_chunk", "content": think_part}
            if reply_part:
                return {"type": "reply_chunk", "content": reply_part}
        if delta.tool_calls:
            return {"type": "tool_call_delta", "tool_calls": delta.tool_calls}
        return None


class _FakeDeepSearchOrchestrator:
    """假深度搜索编排器：模拟耗时搜索并 emit 子事件。"""

    def deep_search(self, query, language="zh-CN", max_rounds=8,
                    results_per_search=32, event_callback=None):
        if event_callback:
            event_callback({"type": "thinking", "content": "开始分析查询..."})
            time.sleep(0.02)
            event_callback({"type": "tool_start", "name": "web_search", "args": {"query": "测试"}})
            time.sleep(0.02)
            event_callback({"type": "tool_result", "name": "web_search",
                            "result": {"result_count": 3, "results": []}})
            time.sleep(0.02)
            event_callback({"type": "reply", "content": "子模型最终摘要"})
        return {
            "query": query,
            "report": "测试报告内容",
            "summary": "测试摘要",
            "confidence": "high",
            "rounds_used": 1,
            "total_urls": 3,
            "fetched_pages": 0,
            "search_queries": ["测试"],
            "elapsed_seconds": 0.1,
        }


def _parse_sse(resp_text: str) -> List[Dict[str, Any]]:
    """解析 SSE 响应文本为事件列表。"""
    events = []
    for line in resp_text.split('\n'):
        line = line.strip()
        if line.startswith('data: '):
            data_str = line[6:]
            if data_str == '[DONE]':
                continue
            try:
                events.append(json.loads(data_str))
            except Exception:
                pass
    return events


def test_chat_action_sse_sub_events():
    from unittest.mock import patch
    import sys
    import main  # 触发路由注册
    from fastapi.testclient import TestClient
    chat_router_module = sys.modules['chat.router']
    from llm import client as llm_client
    from search import deep_search as deep_search_module

    # 清理单例缓存
    llm_client._client_instance = None

    client = TestClient(main.app)

    fake_llm = _FakeLMStudioClient()
    fake_orchestrator = _FakeDeepSearchOrchestrator()

    # 持久化函数也 mock 掉，避免依赖数据库
    saved_messages = []

    def _fake_save_message(device_id, **kwargs):
        saved_messages.append({"device_id": device_id, **kwargs})

    with patch.object(llm_client, 'LMStudioClient', _FakeLMStudioClient), \
         patch.object(llm_client, '_client_instance', fake_llm), \
         patch.object(deep_search_module, 'DeepSearchOrchestrator', _FakeDeepSearchOrchestrator), \
         patch.object(deep_search_module, '_orchestrator_instance', fake_orchestrator), \
         patch.object(chat_router_module, 'save_message', _fake_save_message):

        resp = client.post(
            "/chat/action",
            json={"message": "测试深度搜索", "enable_tools": True, "timestamp": "2026-07-25 11:00:00"},
            headers={"X-Device-Id": "default-device", "X-API-Key": "password"},
        )

    assert resp.status_code == 200, f"HTTP {resp.status_code}: {resp.text[:500]}"
    events = _parse_sse(resp.text)

    print("SSE 事件类型序列:", [list(ev.keys()) for ev in events])

    # 关键断言：必须有 sub_event 事件，并且 sub_event 在 tool_result 之前
    seq = []
    for ev in events:
        if 'sub_event' in ev:
            seq.append('sub_event')
        elif 'tool_result' in ev:
            seq.append('tool_result')
        elif 'tool_calling' in ev:
            seq.append('tool_calling')
        elif 'reply' in ev:
            seq.append('reply')

    print("关键事件序列:", seq)
    assert 'sub_event' in seq, "缺少 sub_event 事件"
    assert 'tool_result' in seq, "缺少 tool_result 事件"

    sub_idx = seq.index('sub_event')
    result_idx = seq.index('tool_result')
    assert sub_idx < result_idx, f"sub_event 应在 tool_result 之前（流式关键），当前序列: {seq}"

    # 验证子事件内容
    sub_events = [ev['sub_event'] for ev in events if 'sub_event' in ev]
    assert len(sub_events) >= 4, f"子事件数量不足: {len(sub_events)}"
    assert sub_events[0]['type'] == 'thinking', f"第一个子事件应为 thinking: {sub_events[0]}"
    assert sub_events[-1]['type'] == 'reply', f"最后一个子事件应为 reply: {sub_events[-1]}"

    # 验证持久化消息中包含 sub_timeline
    assistant_msgs = [m for m in saved_messages if m.get('role') == 'assistant']
    assert len(assistant_msgs) >= 1, "未保存助手消息"
    timeline = assistant_msgs[-1].get('timeline', [])
    tool_events = [ev for ev in timeline if ev.get('type') == 'tool']
    assert len(tool_events) >= 1, "timeline 中缺少工具事件"
    sub_timeline = tool_events[-1].get('sub_timeline', [])
    assert len(sub_timeline) >= 4, f"持久化的 sub_timeline 数量不足: {len(sub_timeline)}"

    print("✓ /chat/action 子事件流式 SSE 集成测试通过")
    print(f"  - 子事件数: {len(sub_events)}")
    print(f"  - 持久化 sub_timeline 数: {len(sub_timeline)}")


if __name__ == "__main__":
    test_chat_action_sse_sub_events()
