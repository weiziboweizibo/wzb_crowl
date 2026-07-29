"""运行测试 10: 通过 /chat/action 端点测试 sub_agent（端到端）"""
import sys
sys.path.insert(0, "/root/pet_ai_backend")

from sub_agent._test_e2e import test_10_chat_action_with_sub_agent

try:
    success = test_10_chat_action_with_sub_agent()
    print(f"\n测试 10 结果: {'✓ 通过' if success else '✗ 失败'}")
    sys.exit(0 if success else 1)
except Exception as e:
    import traceback
    print(f"✗ 测试 10 异常: {type(e).__name__}: {e}")
    traceback.print_exc()
    sys.exit(1)
