"""测试统一后端 API"""
import json
import urllib.request

BASE = "http://localhost:9000"
API_KEY = "password"

def test_health():
    print("=== 测试 /health ===")
    try:
        resp = urllib.request.urlopen(f"{BASE}/health", timeout=5)
        data = json.loads(resp.read())
        print(f"OK: {data}")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False

def test_admin_status():
    print("\n=== 测试 /admin/status ===")
    try:
        req = urllib.request.Request(f"{BASE}/admin/status",
            headers={"Authorization": f"Bearer {API_KEY}"})
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        print(f"OK: running={data.get('running')}, model={data.get('current_model')}")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False

def test_admin_models():
    print("\n=== 测试 /admin/models ===")
    try:
        req = urllib.request.Request(f"{BASE}/admin/models",
            headers={"Authorization": f"Bearer {API_KEY}"})
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        for m in data.get("models", []):
            print(f"  - {m['name']}: model_exists={m['model_exists']}, mmproj_exists={m['mmproj_exists']}")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False

def test_v1_models():
    print("\n=== 测试 /v1/models ===")
    try:
        req = urllib.request.Request(f"{BASE}/v1/models",
            headers={"Authorization": f"Bearer {API_KEY}"})
        resp = urllib.request.urlopen(req, timeout=10)
        data = json.loads(resp.read())
        print(f"OK: {[m['id'] for m in data.get('data', [])]}")
        return True
    except Exception as e:
        print(f"FAIL: {e}")
        return False

def test_chat_completions():
    print("\n=== 测试 /v1/chat/completions ===")
    try:
        body = json.dumps({
            "model": "qwen3.6",
            "messages": [{"role": "user", "content": "说你好"}],
            "max_tokens": 50,
            "stream": False,
        }).encode()
        req = urllib.request.Request(f"{BASE}/v1/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {API_KEY}",
            })
        resp = urllib.request.urlopen(req, timeout=120)
        data = json.loads(resp.read())
        choice = data.get("choices", [{}])[0]
        msg = choice.get("message", {})
        content = msg.get("content", "")[:100]
        reasoning = msg.get("reasoning_content", "")[:50]
        usage = data.get("usage", {})
        print(f"OK: content={content!r}")
        if reasoning:
            print(f"   reasoning={reasoning!r}")
        print(f"   usage={usage}")
        return True
    except Exception as e:
        print(f"FAIL: {type(e).__name__}: {e}")
        return False

def test_chat_streaming():
    print("\n=== 测试 /v1/chat/completions (streaming) ===")
    try:
        body = json.dumps({
            "model": "qwen3.6",
            "messages": [{"role": "user", "content": "说你好"}],
            "max_tokens": 30,
            "stream": True,
        }).encode()
        req = urllib.request.Request(f"{BASE}/v1/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {API_KEY}",
            })
        resp = urllib.request.urlopen(req, timeout=120)
        chunks = 0
        content_parts = []
        for line in resp:
            line = line.decode().strip()
            if line.startswith("data: "):
                payload = line[6:]
                if payload == "[DONE]":
                    break
                try:
                    data = json.loads(payload)
                    delta = data.get("choices", [{}])[0].get("delta", {})
                    c = delta.get("content", "")
                    if c:
                        content_parts.append(c)
                    chunks += 1
                except Exception:
                    pass
        print(f"OK: {chunks} chunks, content={''.join(content_parts)[:100]!r}")
        return True
    except Exception as e:
        print(f"FAIL: {type(e).__name__}: {e}")
        return False


if __name__ == "__main__":
    results = []
    results.append(("health", test_health()))
    results.append(("admin_status", test_admin_status()))
    results.append(("admin_models", test_admin_models()))
    results.append(("v1_models", test_v1_models()))
    results.append(("chat_completions", test_chat_completions()))
    results.append(("chat_streaming", test_chat_streaming()))

    print("\n=== 总结 ===")
    all_ok = True
    for name, ok in results:
        status = "PASS" if ok else "FAIL"
        print(f"  {name}: {status}")
        if not ok:
            all_ok = False
    print(f"\n{'全部通过' if all_ok else '存在失败项'}")
