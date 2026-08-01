"""临时测试脚本：通过 HTTP API 测试 /openclaw/chat 端点

在服务器上执行：python3 /tmp/test_openclaw_http.py
"""
import json
import time
import urllib.request

url = "http://localhost:9000/openclaw/chat"
headers = {
    "X-API-Key": "password",
    "Content-Type": "application/json",
}
data = json.dumps({"message": "ping"}).encode("utf-8")

print(f"[http] POST {url}")
t = time.time()
req = urllib.request.Request(url, data=data, headers=headers, method="POST")
try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        body = resp.read().decode("utf-8")
        elapsed = time.time() - t
        print(f"[http] status={resp.status}, elapsed={elapsed:.1f}s")
        parsed = json.loads(body)
        print(f"[http] ok={parsed.get('ok')}")
        print(f"[http] content: {parsed.get('content', '')[:200]}")
        print(f"[http] session_id: {parsed.get('session_id')}")
        print(f"[http] elapsed_ms: {parsed.get('elapsed_ms')}")
        if parsed.get("error"):
            print(f"[http] error: {parsed['error'][:200]}")
except Exception as e:
    elapsed = time.time() - t
    print(f"[http] 失败 ({elapsed:.1f}s): {type(e).__name__}: {e}")
