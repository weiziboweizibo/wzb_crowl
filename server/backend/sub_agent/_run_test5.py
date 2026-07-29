"""运行测试 5: 子 Agent 调用 web_search 工具"""
import sys
sys.path.insert(0, "/root/pet_ai_backend")

from sub_agent._test_e2e import test_5_with_web_search

try:
    success = test_5_with_web_search()
    print(f"\n测试 5 结果: {'✓ 通过' if success else '✗ 失败'}")
    sys.exit(0 if success else 1)
except Exception as e:
    import traceback
    print(f"✗ 测试 5 异常: {type(e).__name__}: {e}")
    traceback.print_exc()
    sys.exit(1)
