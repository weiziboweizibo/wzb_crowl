#!/bin/bash
# 测试不同 ctx 值加载 Qwythos
echo "=== 卸载当前模型 ==="
lms unload --all 2>&1 | head -3
sleep 2

echo "=== 尝试 ctx=262144 (256K) ==="
lms load -y --gpu max --context-length 262144 --identifier qwythos --ttl 604800 --parallel 1 qwythos 2>&1 | tail -5
echo "Exit: $?"

echo "=== 检查加载结果 ==="
lms ps --json 2>/dev/null | head -c 300
echo ""

if lms ps 2>/dev/null | grep -q "qwythos"; then
    echo "=== ctx=262144 加载成功！测试 Anthropic 端点 ==="
    curl -s -X POST http://localhost:1234/v1/messages \
      -H "Content-Type: application/json" \
      -H "x-api-key: lm-studio" \
      -H "anthropic-version: 2023-06-01" \
      -d '{"model":"qwythos","max_tokens":50,"messages":[{"role":"user","content":"Hello, say hi in one sentence"}]}' \
      --max-time 30
    echo ""
    echo "=== 卸载 qwythos ==="
    lms unload --all 2>&1 | head -3
else
    echo "=== ctx=262144 加载失败，尝试 ctx=131072 (128K) ==="
    lms unload --all 2>&1 | head -3
    sleep 2
    lms load -y --gpu max --context-length 131072 --identifier qwythos --ttl 604800 --parallel 1 qwythos 2>&1 | tail -5
    echo "Exit: $?"
    lms ps 2>/dev/null | head -5
fi

echo "=== 恢复主模型 ==="
lms unload --all 2>&1 | head -3
sleep 2
lms load -y --gpu max --context-length 262144 --identifier qwen3.6 --ttl 604800 --parallel 1 qwen3.6 2>&1 | tail -3
echo "=== DONE ==="
