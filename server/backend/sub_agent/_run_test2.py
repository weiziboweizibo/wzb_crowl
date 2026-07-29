"""运行测试 2: 简单子 Agent 任务（计算 17*23）"""
import sys
sys.path.insert(0, "/root/pet_ai_backend")

from sub_agent._test_e2e import test_2_simple_task_no_tools

try:
    success = test_2_simple_task_no_tools()
    print(f"\n测试 2 结果: {'✓ 通过' if success else '✗ 失败'}")
    sys.exit(0 if success else 1)
except Exception as e:
    import traceback
    print(f"✗ 测试 2 异常: {type(e).__name__}: {e}")
    traceback.print_exc()
    sys.exit(1)
