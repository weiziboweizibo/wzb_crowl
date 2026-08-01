"""测试本地客户端后端转发聊天到远程服务器"""
import json
import urllib.request
import urllib.error


def try_post(path: str, body: dict):
    url = f"http://127.0.0.1:8001{path}"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    print(f"\n>>> POST {path}")
    print(f"    body: {json.dumps(body, ensure_ascii=False)[:200]}")
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            print(f"    Status: {resp.status}")
            if path == "/chat/action":
                # 解析 SSE 流，汇总思考、回复和错误
                thinking = ""
                reply = ""
                error = None
                for line in text.splitlines():
                    if line.startswith("data: "):
                        try:
                            payload = json.loads(line[6:])
                        except json.JSONDecodeError:
                            continue
                        if "thinking_chunk" in payload:
                            thinking += payload["thinking_chunk"]
                        elif "reply_chunk" in payload:
                            reply += payload["reply_chunk"]
                        elif "error" in payload:
                            error = payload["error"]
                print(f"    思考: {thinking[:200]}")
                print(f"    回复: {reply[:500]}")
                if error:
                    print(f"    ⚠️ 错误: {error}")
                else:
                    print(f"    ✅ 无错误，流式响应正常")
            else:
                print(f"    Response: {text[:500]}")
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        print(f"    HTTP Error {e.code}: {e.reason}")
        print(f"    Response body: {body_text[:1000]}")
    except Exception as e:
        print(f"    ERR: {type(e).__name__}: {e}")


# 1) 旧版 OpenAI 风格 /chat（当前服务器期望 {message}，因此会 422，仅作格式提示）
try_post("/chat", {
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "在吗"}],
    "max_tokens": 60,
    "stream": False,
})

# 2) 前端实际使用的 /chat/action（服务器化后正确的请求格式，带上本地时间戳）
import datetime
local_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
try_post("/chat/action", {
    "message": "你好",
    "enable_tools": True,
    "timestamp": local_ts,
})
