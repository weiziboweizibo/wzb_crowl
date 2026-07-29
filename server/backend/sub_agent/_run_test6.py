"""运行测试 6: 递归深度限制"""
import sys
sys.path.insert(0, "/root/pet_ai_backend")

from sub_agent._test_e2e import test_6_recursion_depth

try:
    success = test_6_recursion_depth()
    print(f"\n测试 6 结果: {'✓ 通过' if success else '✗ 失败'}")
    sys.exit(0 if success else 1)
except Exception as e:
    import traceback
    print(f"✗ 测试 6 异常: {type(e).__name__}: {e}")
    traceback.print_exc()
    sys.exit(1)
