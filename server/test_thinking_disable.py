"""直接测试 LM Studio API 禁用思考模式的效果（不通过后端服务）"""
import json
import urllib.request

BASE = "http://localhost:1234/v1"  # LM Studio 默认端口
API_KEY = "lm-studio"
MODEL = "qwen3-6b-instruct-2507-gguf"  # 根据实际情况调整

prompt = """请回复"你好，世界"四个字。"""


def test_request(label, extra_body=None):
    """测试不同的 extra_body 配置"""
    print(f"\n=== {label} ===")
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": 500,
        "stream": False,
    }
    if extra_body:
        body.update(extra_body)

    data = json.dumps(body).encode()
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            r = json.loads(resp.read())
        choice = r["choices"][0]
        msg = choice["message"]
        content = msg.get("content", "") or ""
        reasoning = msg.get("reasoning_content", "") or ""
        print(f"  finish_reason: {choice.get('finish_reason')}")
        print(f"  content_len: {len(content)}")
        print(f"  reasoning_len: {len(reasoning)}")
        print(f"  content: {content[:300]}")
        if reasoning:
            print(f"  reasoning前200字: {reasoning[:200]}")
        usage = r.get("usage", {})
        print(f"  usage: prompt={usage.get('prompt_tokens')}, completion={usage.get('completion_tokens')}")
    except Exception as e:
        print(f"  失败: {type(e).__name__}: {e}")


# 先获取可用模型列表
print("=== 获取模型列表 ===")
try:
    req = urllib.request.Request(
        f"{BASE}/models",
        headers={"Authorization": f"Bearer {API_KEY}"},
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        r = json.loads(resp.read())
    models = [m["id"] for m in r.get("data", [])]
    print(f"  可用模型: {models}")
    if models:
        MODEL = models[0]
        print(f"  使用模型: {MODEL}")
except Exception as e:
    print(f"  获取模型失败: {type(e).__name__}: {e}")

# 测试 1：默认（思考开启）
test_request("默认（思考开启）")

# 测试 2：chat_template_kwargs
test_request("chat_template_kwargs", {"chat_template_kwargs": {"enable_thinking": False}})

# 测试 3：enable_thinking（vLLM 语法）
test_request("enable_thinking=False", {"enable_thinking": False})

# 测试 4：/no_think 指令
print("\n=== /no_think 指令 ===")
body = {
    "model": MODEL,
    "messages": [{"role": "user", "content": prompt + "\n/no_think"}],
    "temperature": 0.3,
    "max_tokens": 500,
    "stream": False,
    "chat_template_kwargs": {"enable_thinking": False},
}
data = json.dumps(body).encode()
req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=data,
    headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    },
)
try:
    with urllib.request.urlopen(req, timeout=120) as resp:
        r = json.loads(resp.read())
    choice = r["choices"][0]
    msg = choice["message"]
    content = msg.get("content", "") or ""
    reasoning = msg.get("reasoning_content", "") or ""
    print(f"  finish_reason: {choice.get('finish_reason')}")
    print(f"  content_len: {len(content)}")
    print(f"  reasoning_len: {len(reasoning)}")
    print(f"  content: {content[:300]}")
    if reasoning:
        print(f"  reasoning前200字: {reasoning[:200]}")
    usage = r.get("usage", {})
    print(f"  usage: prompt={usage.get('prompt_tokens')}, completion={usage.get('completion_tokens')}")
except Exception as e:
    print(f"  失败: {type(e).__name__}: {e}")

print("\n=== 测试完成 ===")
