"""测试 Qwythos 模型切换和 Anthropic 端点"""
import sys
import time
sys.path.insert(0, "/root/pet_ai_backend")

from model_manager import model_manager
import config as cfg

print(f"[TEST] 默认模型: {cfg.DEFAULT_MODEL}")
print(f"[TEST] Claude 模型: {cfg.CLAUDE_CODE_MODEL}")

# 1. 确保主模型已加载
print("\n[1] 确保主模型已加载...")
result = model_manager.load_model(cfg.DEFAULT_MODEL)
print(f"    结果: {result}")

# 2. 切换到 Qwythos
print("\n[2] 切换到 Qwythos...")
t0 = time.time()
result = model_manager.switch_to_model(cfg.CLAUDE_CODE_MODEL, reason="test")
elapsed = time.time() - t0
print(f"    结果: {result}")
print(f"    耗时: {elapsed:.1f}s")

# 3. 检查状态
status = model_manager.get_status()
print(f"\n[3] 当前状态:")
print(f"    current_model: {status['current_model']}")
print(f"    loaded_models: {status['loaded_models']}")
print(f"    llama_server_count: {status['llama_server_count']}")

# 4. 测试 Anthropic 端点（直接访问 LM Studio 1234 端口）
print("\n[4] 测试 Anthropic 端点 (LM Studio 1234)...")
import urllib.request
import json
req_body = json.dumps({
    "model": "qwythos",
    "max_tokens": 50,
    "messages": [{"role": "user", "content": "Hello, say hi in one sentence"}]
}).encode("utf-8")
req = urllib.request.Request(
    "http://localhost:1234/v1/messages",
    data=req_body,
    headers={
        "Content-Type": "application/json",
        "x-api-key": "lm-studio",
        "anthropic-version": "2023-06-01",
    },
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"    成功! type={data.get('type')}")
        content = data.get("content", [])
        for block in content:
            if block.get("type") == "text":
                print(f"    回复: {block.get('text', '')[:200]}")
except Exception as e:
    print(f"    失败: {type(e).__name__}: {e}")

# 5. 测试通过后端代理（9000 端口）访问 Anthropic 端点
print("\n[5] 测试通过后端代理 (9000) 访问 Anthropic 端点...")
req2 = urllib.request.Request(
    "http://localhost:9000/v1/messages",
    data=req_body,
    headers={
        "Content-Type": "application/json",
        "x-api-key": "password",
        "anthropic-version": "2023-06-01",
    },
    method="POST",
)
try:
    with urllib.request.urlopen(req2, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print(f"    成功! type={data.get('type')}")
        content = data.get("content", [])
        for block in content:
            if block.get("type") == "text":
                print(f"    回复: {block.get('text', '')[:200]}")
except Exception as e:
    print(f"    失败: {type(e).__name__}: {e}")

# 6. 恢复主模型
print("\n[6] 恢复主模型...")
t0 = time.time()
result = model_manager.restore_default_model(reason="test_done")
elapsed = time.time() - t0
print(f"    结果: {result}")
print(f"    耗时: {elapsed:.1f}s")

status = model_manager.get_status()
print(f"\n[7] 最终状态:")
print(f"    current_model: {status['current_model']}")
print(f"    loaded_models: {status['loaded_models']}")

print("\n=== 测试完成 ===")
