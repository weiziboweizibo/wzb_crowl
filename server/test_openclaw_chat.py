"""临时测试脚本：验证 OpenClawBridge.chat() 能正常工作

在服务器上执行：cd /root/pet_ai_backend && python3 /tmp/test_openclaw_chat.py
"""
import asyncio
import sys
import time

sys.path.insert(0, "/root/pet_ai_backend")

from openclaw.bridge import get_bridge


async def main():
    bridge = get_bridge()
    print(f"[test] bridge.script = {bridge.script}")
    print(f"[test] bridge.agent_id = {bridge.agent_id}")
    print(f"[test] bridge.timeout = {bridge.timeout}")

    # 1. 健康检查
    health = await bridge.health()
    print(f"[test] health = {health}")

    # 2. is_available
    available = await bridge.is_available()
    print(f"[test] is_available = {available}")

    if not available:
        print("[test] OpenClaw 不可用，跳过对话测试")
        return

    # 3. 对话测试
    print("[test] 开始对话测试...")
    t = time.time()
    result = await bridge.chat("你好，请用一句话简单回复确认你能正常工作")
    elapsed = time.time() - t
    print(f"[test] ok={result.ok}, elapsed={elapsed:.1f}s, session_id={result.session_id}")
    print(f"[test] content (前 300 字): {result.content[:300]}")
    if result.error:
        print(f"[test] error: {result.error[:300]}")


if __name__ == "__main__":
    asyncio.run(main())
