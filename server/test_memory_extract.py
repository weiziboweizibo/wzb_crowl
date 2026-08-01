"""测试记忆提取的脚本（在服务器上执行）"""
import urllib.request
import json
import time

BASE = "http://localhost:9000"
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": "Bearer password",
    "X-Device-Id": "test-memory-device",
}

# 1. 发送对话
print("=== 1. 发送测试对话 ===")
data = json.dumps({
    "message": "我叫张三，是一名软件工程师，我喜欢用Python编程，养了一只叫小白的猫"
}).encode()

req = urllib.request.Request(f"{BASE}/chat", data=data, headers=HEADERS)
try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        r = json.loads(resp.read())
        print(f"回复: {r.get('reply', '')[:200]}")
        print(f"思考: {r.get('thinking', '')[:100]}")
except Exception as e:
    print(f"对话失败: {type(e).__name__}: {e}")
    import sys
    sys.exit(1)

# 2. 等待记忆提取完成（后台线程，LLM 调用需要约 120-180 秒）
print("\n=== 2. 等待记忆提取（180秒）===")
time.sleep(180)

# 3. 检查记忆
print("\n=== 3. 检查记忆 ===")
req2 = urllib.request.Request(f"{BASE}/memory/list", headers=HEADERS)
try:
    with urllib.request.urlopen(req2, timeout=10) as resp:
        r = json.loads(resp.read())
        print(f"记忆总数: {r.get('count', 0)}")
        for m in r.get("memories", []):
            print(f"  [{m.get('type')}] {m.get('content', '')[:80]}")
            print(f"    importance={m.get('importance')}, source={m.get('source')}")
except Exception as e:
    print(f"查询记忆失败: {type(e).__name__}: {e}")

# 4. 检查记忆统计
print("\n=== 4. 记忆统计 ===")
req3 = urllib.request.Request(f"{BASE}/memory/stats", headers=HEADERS)
try:
    with urllib.request.urlopen(req3, timeout=10) as resp:
        r = json.loads(resp.read())
        print(json.dumps(r, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"统计失败: {type(e).__name__}: {e}")

print("\n=== 测试完成 ===")
