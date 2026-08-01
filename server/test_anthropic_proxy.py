"""测试后端 9000 端口的 Anthropic 代理路由"""
import urllib.request
import json

body = json.dumps({
    "model": "qwen3.6",
    "max_tokens": 50,
    "messages": [{"role": "user", "content": "Say hi in one word"}]
}).encode("utf-8")

req = urllib.request.Request(
    "http://localhost:9000/v1/messages",
    data=body,
    headers={
        "Content-Type": "application/json",
        "x-api-key": "password",
        "anthropic-version": "2023-06-01",
    },
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print("OK type=", data.get("type"))
        print("model=", data.get("model"))
        for block in data.get("content", []):
            if block.get("type") == "text":
                print("reply:", block.get("text", "")[:200])
except urllib.error.HTTPError as e:
    print("HTTP FAIL:", e.code, e.read().decode("utf-8", errors="replace")[:300])
except Exception as e:
    print("FAIL:", type(e).__name__, e)
