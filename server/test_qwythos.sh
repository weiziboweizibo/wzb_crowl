#!/bin/bash
# 测试 Qwythos 模型加载和 Anthropic 端点
echo "=== 1. 检查当前已加载模型 ==="
lms ps --json 2>/dev/null | head -c 500
echo ""

echo "=== 2. 导入 Qwythos 模型 ==="
lms import /root/models/Qwythos/Qwythos-9B-Claude-Mythos-5-1M-Q8_0.gguf --identifier qwythos 2>&1 | head -5

echo "=== 3. 卸载当前模型（如有）==="
lms unload --all 2>&1 | head -3

echo "=== 4. 加载 Qwythos 模型 ==="
lms load -y --gpu max --context-length 1048576 --identifier qwythos --ttl 604800 --parallel 1 qwythos 2>&1 | tail -20

echo "=== 5. 检查加载结果 ==="
lms ps --json 2>/dev/null | head -c 500
echo ""

echo "=== 6. 测试 Anthropic 端点 ==="
curl -s -X POST http://localhost:1234/v1/messages \
  -H "Content-Type: application/json" \
  -H "x-api-key: lm-studio" \
  -H "anthropic-version: 2023-06-01" \
  -d '{"model":"qwythos","max_tokens":50,"messages":[{"role":"user","content":"Hello, say hi in one sentence"}]}' \
  --max-time 30
echo ""

echo "=== 7. 恢复主模型 ==="
lms unload --all 2>&1 | head -3
lms load -y --gpu max --context-length 262144 --identifier qwen3.6 --ttl 604800 --parallel 1 qwen3.6 2>&1 | tail -10

echo "=== DONE ==="
