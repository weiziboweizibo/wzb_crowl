#!/usr/bin/env python3
"""端到端测试：sub_agent 流式输出 + 可视化集成

测试场景：
  1. 调用 /chat/action 触发 sub_agent 工具调用
  2. 验证 SSE 流中包含 sub_event 事件（子 Agent 的流式输出）
  3. 验证可视化图谱中有节点创建

用法：python _test_streaming.py
"""
import json
import sys
import time
import urllib.request
import urllib.error

BASE_URL = "http://XXX.XX.XX.XX:9000"
API_KEY = "password"
DEVICE_ID = "test-streaming-device"


def test_visualization_graph():
    """测试可视化图谱API"""
    print("\n=== 测试1: 可视化图谱 API ===")
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/visualization/graph",
            headers={"X-API-Key": API_KEY},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"  节点数: {len(data.get('nodes', []))}")
            print(f"  边数: {len(data.get('edges', []))}")
            print(f"  主 Agent ID: {data.get('main_agent_id')}")
            return True
    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")
        return False


def test_visualization_clear():
    """测试清空图谱"""
    print("\n=== 测试2: 清空图谱 ===")
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/visualization/clear",
            method="POST",
            headers={"X-API-Key": API_KEY},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"  结果: {data.get('status')}")
            return data.get("status") == "ok"
    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")
        return False


def test_chat_action_streaming():
    """测试 chat/action 流式输出（触发 sub_agent）"""
    print("\n=== 测试3: chat/action 流式输出（sub_agent） ===")

    # 构造一个会触发 sub_agent 的消息
    message = """请使用 sub_agent 工具创建一个子 Agent，计算 17 * 23 的结果。
子 Agent 的系统提示词：你是一个数学助手，请直接计算并返回结果。
子 Agent 的任务：计算 17 * 23"""

    payload = json.dumps({
        "message": message,
        "enable_tools": True,
        "max_steps": 10,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL}/chat/action",
        data=payload,
        headers={
            "X-API-Key": API_KEY,
            "X-Device-Id": DEVICE_ID,
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        method="POST",
    )

    try:
        start_time = time.time()
        event_count = 0
        sub_event_count = 0
        tool_calling_count = 0
        reply_chunks = 0
        has_sub_agent = False
        has_lifecycle = False

        with urllib.request.urlopen(req, timeout=300) as resp:
            buffer = ""
            for chunk in iter(lambda: resp.read(1024), b""):
                buffer += chunk.decode("utf-8", errors="ignore")
                while "\n\n" in buffer:
                    event_str, buffer = buffer.split("\n\n", 1)
                    for line in event_str.split("\n"):
                        if line.startswith("data: "):
                            try:
                                event = json.loads(line[6:])
                                event_count += 1

                                # 统计事件类型
                                if "sub_event" in event:
                                    sub_event_count += 1
                                    sub_ev = event.get("sub_event", {})
                                    if sub_ev.get("type") == "lifecycle":
                                        has_lifecycle = True
                                        action = sub_ev.get("action", "")
                                        print(f"  [生命周期] {action}: model={sub_ev.get('model')}, depth={sub_ev.get('depth')}")
                                    elif sub_ev.get("type") == "reply_chunk":
                                        print(f"  [子Agent回复片段] {sub_ev.get('content', '')[:50]}")
                                    elif sub_ev.get("type") == "tool_start":
                                        print(f"  [子Agent工具] {sub_ev.get('name')}")
                                if "tool_calling" in event:
                                    tool_calling_count += 1
                                    tool_name = event["tool_calling"]
                                    print(f"  [工具调用] {tool_name}")
                                    if tool_name == "sub_agent":
                                        has_sub_agent = True
                                if "reply_chunk" in event:
                                    reply_chunks += 1
                                if "done" in event:
                                    print(f"  [完成] 总事件: {event_count}, 子事件: {sub_event_count}, 工具调用: {tool_calling_count}")
                                    elapsed = time.time() - start_time
                                    print(f"  耗时: {elapsed:.1f}s")
                                    return {
                                        "success": True,
                                        "has_sub_agent": has_sub_agent,
                                        "has_lifecycle": has_lifecycle,
                                        "sub_event_count": sub_event_count,
                                        "elapsed": elapsed,
                                    }
                            except json.JSONDecodeError:
                                pass

        print(f"  流结束（未收到 done 事件）")
        print(f"  总事件: {event_count}, 子事件: {sub_event_count}, 工具调用: {tool_calling_count}")
        elapsed = time.time() - start_time
        print(f"  耗时: {elapsed:.1f}s")
        return {
            "success": False,
            "has_sub_agent": has_sub_agent,
            "has_lifecycle": has_lifecycle,
            "sub_event_count": sub_event_count,
            "elapsed": elapsed,
        }

    except urllib.error.HTTPError as e:
        print(f"  HTTP 错误: {e.code} - {e.reason}")
        body = e.read().decode("utf-8", errors="ignore")[:500]
        print(f"  响应: {body}")
        return {"success": False, "error": f"HTTP {e.code}"}
    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")
        return {"success": False, "error": str(e)}


def test_visualization_after_chat():
    """测试对话后可视化图谱是否有节点"""
    print("\n=== 测试4: 对话后检查可视化图谱 ===")
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/visualization/graph",
            headers={"X-API-Key": API_KEY},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            nodes = data.get("nodes", [])
            edges = data.get("edges", [])
            print(f"  节点数: {len(nodes)}")
            print(f"  边数: {len(edges)}")
            for node in nodes:
                print(f"  节点: {node.get('name')} (type={node.get('type')}, status={node.get('status')})")
            return len(nodes) > 0
    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")
        return False


def main():
    print("=" * 60)
    print("sub_agent 流式输出 + 可视化集成 端到端测试")
    print("=" * 60)

    results = []

    # 测试1: 可视化图谱 API
    results.append(("可视化图谱 API", test_visualization_graph()))

    # 测试2: 清空图谱
    results.append(("清空图谱", test_visualization_clear()))

    # 测试3: chat/action 流式输出
    stream_result = test_chat_action_streaming()
    results.append(("chat/action 流式输出", stream_result.get("success", False)))
    print(f"  sub_agent 被调用: {stream_result.get('has_sub_agent', False)}")
    print(f"  生命周期事件: {stream_result.get('has_lifecycle', False)}")
    print(f"  子事件总数: {stream_result.get('sub_event_count', 0)}")

    # 测试4: 对话后检查可视化图谱
    results.append(("对话后可视化节点", test_visualization_after_chat()))

    # 汇总
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)
    passed = 0
    for name, ok in results:
        status = "✓ 通过" if ok else "✗ 失败"
        print(f"  {name}: {status}")
        if ok:
            passed += 1
    print(f"\n总计: {passed}/{len(results)} 通过")

    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
