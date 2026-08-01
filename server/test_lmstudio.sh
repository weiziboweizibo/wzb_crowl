#!/bin/bash
# 测试 LM Studio llama-server 推理
echo "=== 测试 43095 端口（llama-server 直接端口） ==="
curl -s --max-time 30 -X POST http://127.0.0.1:43095/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer hwehz-nxecpBNdJQeE35U87JhobA6apKnZQ01fHAnKQ" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "你好"}],
    "max_tokens": 50,
    "stream": false
  }' 2>&1 | head -c 1000
echo ""
echo ""
echo "=== 测试 12345 端口（LM Studio 代理端口） ==="
curl -s --max-time 5 -X POST http://127.0.0.1:12345/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lm-studio" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "你好"}],
    "max_tokens": 50,
    "stream": false
  }' 2>&1 | head -c 500
echo ""
echo ""
echo "=== 检查 LM Studio 端口配置 ==="
ss -tlnp 2>/dev/null | grep -E '12345|43095|9000'
