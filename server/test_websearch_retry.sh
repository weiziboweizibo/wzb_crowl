#!/bin/bash
# 等待 model_manager 自动修复并重新测试 web_search
echo "=== 等待 model_manager 自动修复（最多 180 秒） ==="
for i in $(seq 1 60); do
    sleep 3
    # 检查 llama-server 是否恢复
    LLAMA=$(ps aux | grep llama-server | grep -v grep | head -1)
    if [ -n "$LLAMA" ]; then
        echo "[$i] llama-server 已恢复"
        echo "$LLAMA" | head -c 200
        echo ""
        # 验证推理能力
        echo "=== 验证推理 ==="
        curl -s --max-time 30 -X POST http://127.0.0.1:1234/v1/chat/completions \
          -H "Content-Type: application/json" \
          -H "Authorization: Bearer lm-studio" \
          -d '{"model":"qwen3.6","messages":[{"role":"user","content":"1+1=?"}],"max_tokens":50,"stream":false,"chat_template_kwargs":{"enable_thinking":false}}' 2>/dev/null | head -c 300
        echo ""
        break
    fi
    echo "[$i] waiting for llama-server..."
done

echo ""
echo "=== 重新测试 web_search ==="
cat > /tmp/test_search.json <<'EOF'
{
    "task": "请用 web_search 工具搜索「今天日期」，然后告诉我今天是几月几号。",
    "max_steps": 5
}
EOF
RESULT=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: password" -d @/tmp/test_search.json http://localhost:9000/langgraph/complex-task)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
