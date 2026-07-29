"""sub_agent 模块导入测试（在服务器上执行）

测试内容：
  1. 模块导入是否成功
  2. SUB_AGENT_TOOL_SCHEMA 是否正确
  3. list_available_models() 是否能正确列出模型
  4. sync_run_sub_agent 函数签名是否正确
"""
import sys
import os

# 确保使用 venv
print(f"Python: {sys.executable}")
print(f"Working dir: {os.getcwd()}")

# 测试 1: 模块导入
print("\n=== 测试 1: 模块导入 ===")
try:
    from sub_agent.runner import (
        sync_run_sub_agent,
        list_available_models,
        run_sub_agent,
        SUB_AGENT_TOOL_SCHEMA,
    )
    print("✓ 模块导入成功")
except Exception as e:
    print(f"✗ 模块导入失败: {type(e).__name__}: {e}")
    sys.exit(1)

# 测试 2: SUB_AGENT_TOOL_SCHEMA
print("\n=== 测试 2: SUB_AGENT_TOOL_SCHEMA ===")
try:
    func_def = SUB_AGENT_TOOL_SCHEMA.get("function", {})
    name = func_def.get("name", "")
    params = func_def.get("parameters", {}).get("properties", {})
    required = func_def.get("parameters", {}).get("required", [])
    print(f"  工具名: {name}")
    print(f"  参数: {list(params.keys())}")
    print(f"  必填参数: {required}")
    assert name == "sub_agent", f"工具名应为 sub_agent，实际为 {name}"
    assert "task" in required, "task 应为必填参数"
    assert "system_prompt" in required, "system_prompt 应为必填参数"
    print("✓ Schema 校验通过")
except Exception as e:
    print(f"✗ Schema 校验失败: {type(e).__name__}: {e}")
    sys.exit(1)

# 测试 3: list_available_models
print("\n=== 测试 3: list_available_models ===")
try:
    models = list_available_models()
    print(f"  发现 {len(models)} 个可用模型:")
    for m in models:
        print(
            f"    - {m['name']}: in_config={m['in_config']}, "
            f"context={m.get('context_length', 'N/A')}, "
            f"thinking={m.get('enable_thinking', False)}"
        )
    # 验证 UI-TARS 被排除
    ui_tars_models = [m for m in models if "ui-tars" in m["name"].lower() or "UI-TARS" in m["name"]]
    assert not ui_tars_models, f"UI-TARS 应被排除，但发现: {ui_tars_models}"
    print("✓ UI-TARS 已正确排除")
    # 验证 qwen3.6 在列表中
    qwen_models = [m for m in models if "qwen" in m["name"].lower()]
    assert qwen_models, "qwen3.6 应在可用模型列表中"
    print("✓ qwen3.6 已正确列出")
except Exception as e:
    print(f"✗ 模型列表测试失败: {type(e).__name__}: {e}")
    sys.exit(1)

# 测试 4: 函数签名
print("\n=== 测试 4: sync_run_sub_agent 函数签名 ===")
try:
    import inspect
    sig = inspect.signature(sync_run_sub_agent)
    params = list(sig.parameters.keys())
    print(f"  参数: {params}")
    expected = ["task", "system_prompt", "model", "max_steps", "device_id", "main_loop", "depth"]
    for p in expected:
        assert p in params, f"缺少参数: {p}"
    print("✓ 函数签名正确")
except Exception as e:
    print(f"✗ 函数签名测试失败: {type(e).__name__}: {e}")
    sys.exit(1)

# 测试 5: 参数校验
print("\n=== 测试 5: 参数校验 ===")
try:
    # 空 task
    result = sync_run_sub_agent(task="", system_prompt="test")
    assert "error" in result, "空 task 应返回 error"
    print("  ✓ 空 task 校验通过")

    # 空 system_prompt
    result = sync_run_sub_agent(task="test", system_prompt="")
    assert "error" in result, "空 system_prompt 应返回 error"
    print("  ✓ 空 system_prompt 校验通过")

    # 无事件循环
    result = sync_run_sub_agent(task="test", system_prompt="test", main_loop=None)
    # 在测试环境中可能没有事件循环，应该返回 error
    print(f"  无事件循环测试结果: {list(result.keys())}")
    print("✓ 参数校验通过")
except Exception as e:
    print(f"✗ 参数校验测试失败: {type(e).__name__}: {e}")
    sys.exit(1)

print("\n" + "=" * 50)
print("✓ 所有基础测试通过！")
print("=" * 50)
