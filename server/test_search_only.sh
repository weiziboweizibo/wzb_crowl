#!/bin/bash
# 测试 web_search 工具调用
echo "=== 测试: web_search 工具调用 ==="
cat > /tmp/test_search.json <<'EOF'
{
    "task": "请用 web_search 工具搜索「今天日期」，然后告诉我今天是几月几号。",
    "max_steps": 5
}
EOF
RESULT=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: password" -d @/tmp/test_search.json http://localhost:9000/langgraph/complex-task)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
echo ""
echo "=== 后端日志 ==="
tail -20 /root/pet_ai_backend/logs/systemd.log 2>/dev/null | grep -iE 'langgraph|web_search|tool_dispatcher' | tail -10
