#!/usr/bin/env python3
"""综合端到端测试：测试不同任务场景（PDF总结、编程、联网搜索、子Agent）

测试场景：
  1. 联网搜索任务（web_search）
  2. 编程任务（claude_code 或直接代码生成）
  3. 子Agent任务（sub_agent）
  4. 简单对话（无工具调用）
  5. 可视化图谱验证

用法：python _test_e2e_all.py
"""
import json
import sys
import time
import urllib.request
import urllib.error

BASE_URL = "http://XXX.XX.XX.XX:9000"
API_KEY = "password"
DEVICE_ID = "test-e2e-all"


def call_chat_action(message: str, max_steps: int = 1000, timeout: int = 600, device_id: str = None):
    """调用 /chat/action 端点，返回事件统计"""
    payload = json.dumps({
        "message": message,
        "enable_tools": True,
        "max_steps": max_steps,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{BASE_URL}/chat/action",
        data=payload,
        headers={
            "X-API-Key": API_KEY,
            "X-Device-Id": device_id or DEVICE_ID,
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        method="POST",
    )

    start_time = time.time()
    event_count = 0
    sub_event_count = 0
    tool_calls = []
    reply_chunks = 0
    thinking_chunks = 0
    final_reply = ""
    has_done = False
    has_error = False
    error_msg = ""

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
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

                                if "tool_calling" in event:
                                    tool_calls.append(event["tool_calling"])
                                if "sub_event" in event:
                                    sub_event_count += 1
                                if "reply_chunk" in event:
                                    reply_chunks += 1
                                    final_reply += event["reply_chunk"]
                                if "thinking_chunk" in event:
                                    thinking_chunks += 1
                                if "done" in event:
                                    has_done = True
                                if "error" in event:
                                    has_error = True
                                    error_msg = event.get("error", "")
                            except json.JSONDecodeError:
                                pass

        elapsed = time.time() - start_time
        return {
            "success": has_done and not has_error,
            "event_count": event_count,
            "sub_event_count": sub_event_count,
            "tool_calls": tool_calls,
            "reply_chunks": reply_chunks,
            "thinking_chunks": thinking_chunks,
            "final_reply": final_reply[:500],
            "elapsed": elapsed,
            "error": error_msg,
        }
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")[:500]
        return {"success": False, "error": f"HTTP {e.code}: {body}"}
    except Exception as e:
        return {"success": False, "error": f"{type(e).__name__}: {e}"}


def get_visualization_graph():
    """获取可视化图谱"""
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/visualization/graph",
            headers={"X-API-Key": API_KEY},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


def clear_visualization():
    """清空可视化图谱"""
    try:
        req = urllib.request.Request(
            f"{BASE_URL}/visualization/clear",
            method="POST",
            headers={"X-API-Key": API_KEY},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        return {"error": str(e)}


def test_simple_chat():
    """测试1: 简单对话（无工具调用）"""
    print("\n=== 测试1: 简单对话 ===")
    result = call_chat_action(
        "你好，请用一句话介绍你自己。",
        max_steps=1,
        timeout=120,
        device_id="test-simple",
    )
    print(f"  成功: {result['success']}")
    print(f"  耗时: {result['elapsed']:.1f}s")
    print(f"  事件数: {result['event_count']}")
    print(f"  工具调用: {result['tool_calls']}")
    print(f"  回复片段: {result['reply_chunks']}")
    print(f"  回复预览: {result['final_reply'][:200]}")
    if result.get("error"):
        print(f"  错误: {result['error']}")
    return result["success"]


def test_web_search():
    """测试2: 联网搜索"""
    print("\n=== 测试2: 联网搜索 ===")
    result = call_chat_action(
        "请使用 web_search 工具搜索'2026年最新AI模型'，并简要总结搜索结果。",
        max_steps=5,
        timeout=300,
        device_id="test-search",
    )
    print(f"  成功: {result['success']}")
    print(f"  耗时: {result['elapsed']:.1f}s")
    print(f"  事件数: {result['event_count']}")
    print(f"  工具调用: {result['tool_calls']}")
    print(f"  子事件数: {result['sub_event_count']}")
    print(f"  回复预览: {result['final_reply'][:300]}")
    if result.get("error"):
        print(f"  错误: {result['error']}")
    return result["success"] and "web_search" in result["tool_calls"]


def test_programming():
    """测试3: 编程任务"""
    print("\n=== 测试3: 编程任务 ===")
    result = call_chat_action(
        "请用Python写一个快速排序算法，并解释其工作原理。直接给出代码和说明，不需要使用工具。",
        max_steps=1,
        timeout=120,
        device_id="test-code",
    )
    print(f"  成功: {result['success']}")
    print(f"  耗时: {result['elapsed']:.1f}s")
    print(f"  事件数: {result['event_count']}")
    print(f"  回复片段: {result['reply_chunks']}")
    print(f"  回复预览: {result['final_reply'][:300]}")
    if result.get("error"):
        print(f"  错误: {result['error']}")
    return result["success"]


def test_sub_agent():
    """测试4: 子Agent任务"""
    print("\n=== 测试4: 子Agent任务 ===")
    result = call_chat_action(
        "请使用 sub_agent 工具创建一个子 Agent，计算 17 * 23 的结果。\n"
        "子 Agent 的系统提示词：你是一个数学助手，请直接计算并返回结果。\n"
        "子 Agent 的任务：计算 17 * 23",
        max_steps=10,
        timeout=300,
        device_id="test-subagent",
    )
    print(f"  成功: {result['success']}")
    print(f"  耗时: {result['elapsed']:.1f}s")
    print(f"  事件数: {result['event_count']}")
    print(f"  工具调用: {result['tool_calls']}")
    print(f"  子事件数: {result['sub_event_count']}")
    print(f"  回复预览: {result['final_reply'][:300]}")
    if result.get("error"):
        print(f"  错误: {result['error']}")
    return result["success"] and "sub_agent" in result["tool_calls"]


def test_visualization_nodes():
    """测试5: 验证可视化图谱节点"""
    print("\n=== 测试5: 验证可视化图谱 ===")
    graph = get_visualization_graph()
    if "error" in graph:
        print(f"  失败: {graph['error']}")
        return False

    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])
    print(f"  节点数: {len(nodes)}")
    print(f"  边数: {len(edges)}")

    for node in nodes:
        node_type = node.get("type")
        node_name = node.get("name")
        node_status = node.get("status")
        node_model = node.get("model", "")
        print(f"  节点: {node_name} (type={node_type}, status={node_status}, model={node_model})")

    # 验证至少有主 Agent 节点
    has_main = any(n.get("type") == "main_agent" for n in nodes)
    if not has_main:
        print("  失败: 缺少主 Agent 节点")
        return False

    # 验证有子 Agent 节点（如果之前测试了 sub_agent）
    has_sub = any(n.get("type") == "sub_agent" for n in nodes)
    print(f"  主 Agent 节点: {'✓' if has_main else '✗'}")
    print(f"  子 Agent 节点: {'✓' if has_sub else '✗'}")

    return has_main


def test_clear_graph():
    """测试6: 清空图谱"""
    print("\n=== 测试6: 清空图谱 ===")
    result = clear_visualization()
    print(f"  结果: {result}")

    # 验证清空后只剩主 Agent
    graph = get_visualization_graph()
    nodes = graph.get("nodes", [])
    print(f"  清空后节点数: {len(nodes)}")
    for node in nodes:
        print(f"  剩余节点: {node.get('name')} (type={node.get('type')})")

    # 应该只剩主 Agent 节点（或为空）
    return result.get("status") == "ok"


def main():
    print("=" * 60)
    print("综合端到端测试（PDF总结、编程、联网搜索、子Agent）")
    print("=" * 60)
    print(f"服务器: {BASE_URL}")

    # 先清空图谱
    print("\n--- 清空初始图谱 ---")
    clear_visualization()

    results = []

    # 测试1: 简单对话
    results.append(("简单对话", test_simple_chat()))

    # 测试2: 联网搜索
    results.append(("联网搜索", test_web_search()))

    # 测试3: 编程任务
    results.append(("编程任务", test_programming()))

    # 测试4: 子Agent
    results.append(("子Agent", test_sub_agent()))

    # 测试5: 可视化图谱
    results.append(("可视化图谱", test_visualization_nodes()))

    # 测试6: 清空图谱
    results.append(("清空图谱", test_clear_graph()))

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
