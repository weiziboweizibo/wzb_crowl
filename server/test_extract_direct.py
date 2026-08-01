"""直接测试记忆提取的 LLM 调用（不通过后端服务）"""
import json
import urllib.request
import time

BASE = "http://localhost:1234/v1"
API_KEY = "lm-studio"

# 先获取模型名
req = urllib.request.Request(f"{BASE}/models", headers={"Authorization": f"Bearer {API_KEY}"})
with urllib.request.urlopen(req, timeout=5) as resp:
    r = json.loads(resp.read())
MODEL = r["data"][0]["id"]
print(f"使用模型: {MODEL}")

# 记忆提取 prompt
EXTRACT_PROMPT = """你是记忆提取助手。请从以下对话中提取值得长期记忆的信息。

用户消息: {user_msg}
助手回复: {assistant_msg}

提取规则：
1. 只提取值得长期记忆的信息：
   - semantic: 用户透露的个人事实（姓名、职业、偏好、家庭、技能、 possessions 等）
   - episodic: 重要经历或事件
   - summary: 对话摘要（当对话包含重要决策或计划时）
2. 不要提取寒暄、问候、常识、闲聊
3. 每条记忆简洁、完整、独立（脱离上下文也能理解）
4. 如果对话很简单（如打招呼、简单问答），返回空数组 []
5. 重要性打分：0.3=一般，0.5=中等，0.8=重要，1.0=极重要

以纯 JSON 数组返回（不要 markdown 代码块，不要其他文字）：
[{{"content": "记忆内容", "type": "semantic", "importance": 0.5, "entities": ["相关实体"]}}]

如果没有值得记忆的信息，返回：[]"""

user_msg = "我叫张三，是一名软件工程师，我喜欢用Python编程，养了一只叫小白的猫"
assistant_msg = "你好张三！很高兴认识你。你是一名软件工程师，喜欢用Python编程，还养了一只叫小白的猫，真不错！"

prompt = EXTRACT_PROMPT.format(user_msg=user_msg, assistant_msg=assistant_msg)
prompt_with_nothink = prompt + "\n/no_think"

# 测试 1：默认（思考开启），max_tokens=4096
print("\n=== 测试 1: 默认（思考开启），max_tokens=4096 ===")
body = {
    "model": MODEL,
    "messages": [{"role": "user", "content": prompt}],
    "temperature": 0.3,
    "max_tokens": 4096,
    "stream": False,
}
t0 = time.time()
data = json.dumps(body).encode()
req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=data,
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
)
try:
    with urllib.request.urlopen(req, timeout=180) as resp:
        r = json.loads(resp.read())
    elapsed = time.time() - t0
    choice = r["choices"][0]
    msg = choice["message"]
    content = msg.get("content", "") or ""
    reasoning = msg.get("reasoning_content", "") or ""
    print(f"  耗时: {elapsed:.1f}s")
    print(f"  finish_reason: {choice.get('finish_reason')}")
    print(f"  content_len: {len(content)}")
    print(f"  reasoning_len: {len(reasoning)}")
    print(f"  content前300字: {content[:300]}")
    usage = r.get("usage", {})
    print(f"  usage: prompt={usage.get('prompt_tokens')}, completion={usage.get('completion_tokens')}")
except Exception as e:
    elapsed = time.time() - t0
    print(f"  耗时: {elapsed:.1f}s, 失败: {type(e).__name__}: {e}")

# 测试 2：/no_think + chat_template_kwargs
print("\n=== 测试 2: /no_think + chat_template_kwargs，max_tokens=4096 ===")
body = {
    "model": MODEL,
    "messages": [{"role": "user", "content": prompt_with_nothink}],
    "temperature": 0.3,
    "max_tokens": 4096,
    "stream": False,
    "chat_template_kwargs": {"enable_thinking": False},
}
t0 = time.time()
data = json.dumps(body).encode()
req = urllib.request.Request(
    f"{BASE}/chat/completions",
    data=data,
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"},
)
try:
    with urllib.request.urlopen(req, timeout=180) as resp:
        r = json.loads(resp.read())
    elapsed = time.time() - t0
    choice = r["choices"][0]
    msg = choice["message"]
    content = msg.get("content", "") or ""
    reasoning = msg.get("reasoning_content", "") or ""
    print(f"  耗时: {elapsed:.1f}s")
    print(f"  finish_reason: {choice.get('finish_reason')}")
    print(f"  content_len: {len(content)}")
    print(f"  reasoning_len: {len(reasoning)}")
    print(f"  content前300字: {content[:300]}")
    usage = r.get("usage", {})
    print(f"  usage: prompt={usage.get('prompt_tokens')}, completion={usage.get('completion_tokens')}")
except Exception as e:
    elapsed = time.time() - t0
    print(f"  耗时: {elapsed:.1f}s, 失败: {type(e).__name__}: {e}")

print("\n=== 测试完成 ===")
