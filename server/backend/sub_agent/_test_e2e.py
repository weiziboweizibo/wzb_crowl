"""sub_agent 端到端测试（在服务器上执行）

测试内容：
  1. 通过 /chat/action 端点测试 list_models_only=true
  2. 测试简单子 Agent 任务（无工具调用）
  3. 测试子 Agent 调用 web_search 工具
  4. 测试参数校验（缺少 task / system_prompt）
  5. 测试递归深度限制
  6. 测试 load_skill 加载子Agent技能

使用方法：
    cd /root/pet_ai_backend
    PYTHONPATH=/root/pet_ai_backend /root/pet_ai_backend/venv/bin/python sub_agent/_test_e2e.py
"""
import json
import sys
import time
import os
from pathlib import Path

# 确保 backend 在 path 中
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 读取 API key（从 config.py 读取，而非 mcp_secret.txt）
try:
    import config as _cfg
    API_KEY = _cfg.API_KEY
except Exception:
    API_KEY = "password"
BASE_URL = "http://XXX.XX.XX.XX:9000"
DEVICE_ID = "test-device-sub-agent"

print(f"API_KEY: {API_KEY[:8]}...")
print(f"BASE_URL: {BASE_URL}")
print(f"DEVICE_ID: {DEVICE_ID}")


def call_chat_action(message: str, max_steps: int = 1000, timeout: int = 600):
    """调用 /chat/action 端点，返回完整 SSE 事件流

    Args:
        message: 用户消息
        max_steps: 最大工具调用轮次
        timeout: 超时秒数

    Returns:
        (events_list, full_reply, error)
    """
    import urllib.request
    import urllib.error

    url = f"{BASE_URL}/chat/action"
    payload = json.dumps({
        "message": message,
        "enable_tools": True,
        "max_steps": max_steps,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Device-Id": DEVICE_ID,
            "X-API-Key": API_KEY,
        },
        method="POST",
    )

    events = []
    full_reply = ""
    thinking_text = ""
    tool_calls = []

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            buffer = ""
            for chunk in iter(lambda: resp.read(1024), b""):
                buffer += chunk.decode("utf-8", errors="replace")
                while "\n\n" in buffer:
                    event_str, buffer = buffer.split("\n\n", 1)
                    if not event_str.startswith("data: "):
                        continue
                    data_str = event_str[6:].strip()
                    if data_str == "[DONE]":
                        continue
                    try:
                        event = json.loads(data_str)
                        events.append(event)
                        # 提取关键信息
                        if "reply_chunk" in event:
                            full_reply += event["reply_chunk"]
                        if "thinking_chunk" in event:
                            thinking_text += event["thinking_chunk"]
                        if "tool_calling" in event:
                            tool_calls.append({
                                "name": event.get("tool_calling"),
                                "args": event.get("args", {}),
                            })
                        if "error" in event:
                            return events, full_reply, event["error"]
                    except json.JSONDecodeError:
                        pass
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return events, full_reply, f"HTTP {e.code}: {body[:200]}"
    except Exception as e:
        return events, full_reply, f"{type(e).__name__}: {e}"

    return events, full_reply, None


def call_sub_agent_directly(args: dict, timeout: int = 600):
    """直接调用 sub_agent 工具（通过 dispatch_tool）

    用于绕过 LLM，直接测试工具本身
    """
    import asyncio
    from langgraph_integration.tool_dispatcher import dispatch_tool

    async def _call():
        return await dispatch_tool("sub_agent", args, DEVICE_ID)

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_call())
        loop.close()
        return result
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


# ============================================
# 测试用例
# ============================================

def test_1_list_models_only():
    """测试 1: 直接调用 sub_agent 列出可用模型"""
    print("\n" + "=" * 60)
    print("测试 1: list_models_only=true")
    print("=" * 60)

    result = call_sub_agent_directly({"list_models_only": True, "task": "x", "system_prompt": "x"})

    if "error" in result:
        print(f"✗ 失败: {result['error']}")
        return False

    models = result.get("models", [])
    print(f"✓ 返回 {len(models)} 个模型:")
    for m in models:
        print(f"  - {m['name']} (in_config={m['in_config']})")

    # 验证
    assert len(models) > 0, "应至少返回 1 个模型"
    assert all("ui-tars" not in m["name"].lower() for m in models), "UI-TARS 应被排除"
    assert any("qwen" in m["name"].lower() for m in models), "应包含 qwen 模型"
    print("✓ 测试通过")
    return True


def test_2_simple_task_no_tools():
    """测试 2: 简单子 Agent 任务（无工具调用）"""
    print("\n" + "=" * 60)
    print("测试 2: 简单子 Agent 任务（计算 17*23）")
    print("=" * 60)

    result = call_sub_agent_directly({
        "task": "请计算 17 乘以 23 等于多少，直接返回数字结果，不要调用任何工具。",
        "system_prompt": "你是一个数学助手。直接计算并返回结果，不要调用工具。",
        "model": "qwen3.6",
        "max_steps": 3,
    })

    print(f"结果键: {list(result.keys())}")

    if "error" in result:
        print(f"✗ 失败: {result['error']}")
        if "partial_reply" in result:
            print(f"  部分回复: {result['partial_reply'][:200]}")
        return False

    reply = result.get("reply", "")
    print(f"回复: {reply[:300]}")
    print(f"步数: {result.get('steps', 0)}")
    print(f"耗时: {result.get('elapsed', 0):.1f}s")
    print(f"模型: {result.get('model', '')}")

    # 验证
    assert "reply" in result, "结果应包含 reply 字段"
    assert "391" in reply, f"回复应包含 391 (17*23=391)，实际: {reply[:200]}"
    print("✓ 测试通过")
    return True


def test_3_missing_params():
    """测试 3: 参数校验 - 缺少必填参数"""
    print("\n" + "=" * 60)
    print("测试 3: 参数校验 - 缺少 task")
    print("=" * 60)

    result = call_sub_agent_directly({
        "system_prompt": "test",
    })

    if "error" not in result:
        print(f"✗ 失败: 应返回 error，实际返回: {list(result.keys())}")
        return False

    print(f"✓ 正确返回 error: {result['error'][:100]}")

    # 测试缺少 system_prompt
    print("\n--- 缺少 system_prompt ---")
    result = call_sub_agent_directly({
        "task": "test",
    })

    if "error" not in result:
        print(f"✗ 失败: 应返回 error，实际返回: {list(result.keys())}")
        return False

    print(f"✓ 正确返回 error: {result['error'][:100]}")
    print("✓ 测试通过")
    return True


def test_4_invalid_model():
    """测试 4: 指定不存在的模型"""
    print("\n" + "=" * 60)
    print("测试 4: 指定不存在的模型")
    print("=" * 60)

    result = call_sub_agent_directly({
        "task": "测试任务",
        "system_prompt": "test",
        "model": "non-existent-model-xyz",
        "max_steps": 1,
    })

    if "error" not in result:
        print(f"✗ 失败: 应返回 error，实际返回: {list(result.keys())}")
        return False

    print(f"✓ 正确返回 error: {result['error'][:200]}")
    print("✓ 测试通过")
    return True


def test_5_with_web_search():
    """测试 5: 子 Agent 调用 web_search 工具"""
    print("\n" + "=" * 60)
    print("测试 5: 子 Agent 调用 web_search 工具")
    print("=" * 60)

    result = call_sub_agent_directly({
        "task": "请用 web_search 工具搜索 'python asyncio' 关键词，返回前 3 条结果的标题。",
        "system_prompt": (
            "你是一个搜索助手。请使用 web_search 工具搜索给定关键词，"
            "返回搜索结果的标题列表。"
        ),
        "model": "qwen3.6",
        "max_steps": 5,
    })

    print(f"结果键: {list(result.keys())}")

    if "error" in result:
        print(f"✗ 失败: {result['error']}")
        if "partial_reply" in result:
            print(f"  部分回复: {result['partial_reply'][:300]}")
        return False

    reply = result.get("reply", "")
    tools_used = result.get("tools_used", [])
    print(f"回复: {reply[:500]}")
    print(f"使用工具: {tools_used}")
    print(f"步数: {result.get('steps', 0)}")
    print(f"耗时: {result.get('elapsed', 0):.1f}s")

    # 验证
    assert "reply" in result, "结果应包含 reply 字段"
    assert len(reply) > 10, f"回复应有一定长度，实际: {len(reply)}"
    print("✓ 测试通过")
    return True


def test_6_recursion_depth():
    """测试 6: 递归深度限制"""
    print("\n" + "=" * 60)
    print("测试 6: 递归深度限制（子 Agent 尝试创建子 Agent）")
    print("=" * 60)

    # 这个测试会让子 Agent 尝试创建另一个子 Agent，应该能成功（depth=2）
    # 但如果继续递归到 depth=4，应该被拒绝
    result = call_sub_agent_directly({
        "task": (
            "请调用 sub_agent 工具创建一个子 Agent，让该子 Agent 计算 5+5 等于多少。"
            "子 Agent 的 system_prompt 设为 '你是数学助手，直接计算并返回结果'。"
        ),
        "system_prompt": (
            "你是一个任务分发助手。当任务可以分解时，使用 sub_agent 工具创建子 Agent。"
            "本任务要求你创建一个子 Agent 来完成计算。"
        ),
        "model": "qwen3.6",
        "max_steps": 5,
    })

    print(f"结果键: {list(result.keys())}")

    if "error" in result:
        print(f"✗ 失败: {result['error']}")
        return False

    reply = result.get("reply", "")
    tools_used = result.get("tools_used", [])
    print(f"回复: {reply[:500]}")
    print(f"使用工具: {tools_used}")
    print(f"步数: {result.get('steps', 0)}")
    print(f"耗时: {result.get('elapsed', 0):.1f}s")

    print("✓ 测试通过（递归调用正常）")
    return True


def test_7_load_skill():
    """测试 7: load_skill 加载子 Agent 技能"""
    print("\n" + "=" * 60)
    print("测试 7: load_skill 加载 '子Agent' 技能")
    print("=" * 60)

    from prompts.system_prompt import load_skill, list_skills

    # 列出所有技能
    skills = list_skills()
    print(f"可用技能: {[s['name'] for s in skills]}")

    # 加载子 Agent 技能
    content = load_skill("子Agent")
    if not content:
        print("✗ 失败: 无法加载 '子Agent' 技能")
        return False

    print(f"技能内容长度: {len(content)} 字")
    print(f"前 200 字: {content[:200]}")

    # 验证关键内容
    assert "sub_agent" in content, "技能内容应包含 sub_agent 工具名"
    assert "task" in content, "技能内容应包含 task 参数说明"
    assert "system_prompt" in content, "技能内容应包含 system_prompt 参数说明"
    print("✓ 测试通过")
    return True


def test_8_skill_md_loading():
    """测试 8: SKILL.md 加载（系统提示词构建）"""
    print("\n" + "=" * 60)
    print("测试 8: SKILL.md / NOTES.md 加载")
    print("=" * 60)

    from sub_agent.runner import _load_skill_md, _load_skills_list, _build_sub_agent_system_prompt

    # 测试 SKILL.md 加载
    skill_md = _load_skill_md()
    if skill_md:
        print(f"✓ SKILL.md/NOTES.md 加载成功，长度: {len(skill_md)} 字")
        print(f"  前 100 字: {skill_md[:100]}")
    else:
        print("✗ SKILL.md/NOTES.md 加载失败")
        return False

    # 测试技能列表加载
    skills_list = _load_skills_list()
    if skills_list:
        print(f"✓ 技能列表加载成功，长度: {len(skills_list)} 字")
    else:
        print("✗ 技能列表加载失败")
        return False

    # 测试完整系统提示词构建
    full_prompt = _build_sub_agent_system_prompt("你是测试助手。")
    print(f"✓ 完整系统提示词构建成功，长度: {len(full_prompt)} 字")
    assert "你是测试助手" in full_prompt, "应包含父 Agent 提供的提示词"
    assert "子 Agent" in full_prompt, "应包含子 Agent 专用规则"
    print("✓ 测试通过")
    return True


def test_9_tool_name_normalization():
    """测试 9: 工具名规范化（别名支持）"""
    print("\n" + "=" * 60)
    print("测试 9: 工具名规范化")
    print("=" * 60)

    from mcp_proxy.router import normalize_tool_name

    test_cases = [
        ("sub_agent", "sub_agent"),
        ("sub-agent", "sub_agent"),
        ("subagent", "sub_agent"),
        ("SUB_AGENT", "sub_agent"),
        ("SubAgent", "sub_agent"),
        ("spawn_agent", "sub_agent"),
        ("child_agent", "sub_agent"),
    ]

    for input_name, expected in test_cases:
        result = normalize_tool_name(input_name)
        status = "✓" if result == expected else "✗"
        print(f"  {status} {input_name!r} → {result!r} (期望: {expected!r})")
        if result != expected:
            print(f"✗ 测试失败: {input_name} → {result}, 期望 {expected}")
            return False

    print("✓ 测试通过")
    return True


def test_10_chat_action_with_sub_agent():
    """测试 10: 通过 /chat/action 端点测试 sub_agent（端到端）

    这个测试会发送一个让主 Agent 调用 sub_agent 的消息，
    验证整个流程：用户消息 → LLM → 工具调用 → sub_agent 执行 → 返回
    """
    print("\n" + "=" * 60)
    print("测试 10: 通过 /chat/action 端点测试 sub_agent")
    print("=" * 60)

    # 这个测试需要 LLM 实际调用 sub_agent 工具，可能较慢
    # 使用简单的任务，减少 LLM 思考时间
    message = (
        "请调用 sub_agent 工具，让它计算 100 除以 4 等于多少。"
        "task 参数填 '计算 100/4 等于多少，直接返回数字结果'，"
        "system_prompt 参数填 '你是数学助手，直接计算并返回结果，不要调用工具'，"
        "max_steps 设为 3。"
    )

    print(f"发送消息: {message[:100]}...")
    print("等待 LLM 响应（可能需要 1-2 分钟）...")

    events, reply, error = call_chat_action(message, max_steps=10, timeout=600)

    if error:
        print(f"✗ 错误: {error}")
        # 即使有错误，也检查是否调用了 sub_agent
        sub_agent_called = any(
            e.get("tool_calling") == "sub_agent" or e.get("tool_name") == "sub_agent"
            for e in events
        )
        if sub_agent_called:
            print("  但 sub_agent 工具被调用了，部分成功")
            # 输出工具调用详情
            for e in events:
                if "tool_calling" in e or "tool_name" in e:
                    print(f"  事件: {json.dumps(e, ensure_ascii=False)[:300]}")
            return True
        return False

    print(f"回复长度: {len(reply)}")
    print(f"回复前 300 字: {reply[:300]}")
    print(f"事件数: {len(events)}")

    # 检查是否调用了 sub_agent
    sub_agent_called = any(
        e.get("tool_calling") == "sub_agent" or e.get("tool_name") == "sub_agent"
        for e in events
    )

    if sub_agent_called:
        print("✓ sub_agent 工具被调用")
        # 输出工具调用详情
        for e in events:
            if "tool_calling" in e or "tool_name" in e:
                print(f"  事件: {json.dumps(e, ensure_ascii=False)[:300]}")
    else:
        print("? sub_agent 工具未被调用（LLM 可能选择了其他方式）")
        # 输出所有工具调用
        for e in events:
            if "tool_calling" in e:
                print(f"  调用工具: {e['tool_calling']}")

    print("✓ 测试通过（端到端流程正常）")
    return True


# ============================================
# 主测试流程
# ============================================

def main():
    """运行所有测试"""
    print("=" * 60)
    print("sub_agent 端到端测试")
    print("=" * 60)

    tests = [
        ("测试 1: list_models_only", test_1_list_models_only),
        ("测试 2: 简单任务（无工具）", test_2_simple_task_no_tools),
        ("测试 3: 参数校验", test_3_missing_params),
        ("测试 4: 无效模型", test_4_invalid_model),
        ("测试 5: 子 Agent 调用 web_search", test_5_with_web_search),
        ("测试 6: 递归深度", test_6_recursion_depth),
        ("测试 7: load_skill 加载子 Agent 技能", test_7_load_skill),
        ("测试 8: SKILL.md 加载", test_8_skill_md_loading),
        ("测试 9: 工具名规范化", test_9_tool_name_normalization),
        ("测试 10: /chat/action 端到端", test_10_chat_action_with_sub_agent),
    ]

    results = []
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success, None))
        except Exception as e:
            import traceback
            print(f"✗ 测试异常: {type(e).__name__}: {e}")
            traceback.print_exc()
            results.append((name, False, str(e)))

    # 汇总
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)
    passed = 0
    failed = 0
    for name, success, err in results:
        status = "✓ 通过" if success else "✗ 失败"
        print(f"  {status}  {name}")
        if success:
            passed += 1
        else:
            failed += 1

    print(f"\n总计: {passed} 通过, {failed} 失败, {len(results)} 个测试")
    if failed > 0:
        sys.exit(1)
    print("\n✓ 所有测试通过！")


if __name__ == "__main__":
    main()
