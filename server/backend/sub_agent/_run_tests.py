"""运行不需要 LLM 推理的测试"""
import sys
sys.path.insert(0, "/root/pet_ai_backend")

from sub_agent._test_e2e import (
    test_1_list_models_only,
    test_3_missing_params,
    test_4_invalid_model,
    test_7_load_skill,
    test_8_skill_md_loading,
    test_9_tool_name_normalization,
)

tests = [
    ("测试 1: list_models_only", test_1_list_models_only),
    ("测试 3: 参数校验", test_3_missing_params),
    ("测试 4: 无效模型", test_4_invalid_model),
    ("测试 7: load_skill", test_7_load_skill),
    ("测试 8: SKILL.md 加载", test_8_skill_md_loading),
    ("测试 9: 工具名规范化", test_9_tool_name_normalization),
]

passed = 0
failed = 0
for name, fn in tests:
    try:
        if fn():
            passed += 1
        else:
            failed += 1
    except Exception as e:
        print(f"✗ {name} 异常: {type(e).__name__}: {e}")
        failed += 1

print(f"\n汇总: {passed} 通过, {failed} 失败")
sys.exit(0 if failed == 0 else 1)
