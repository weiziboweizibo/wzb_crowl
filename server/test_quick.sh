#!/bin/bash
# 快速测试 LangGraph 简单对话
echo "=== 测试: 简单对话 ==="
cat > /tmp/test_simple.json <<'EOF'
{
    "task": "请用一句话介绍你自己",
    "max_steps": 3
}
EOF
curl -s --max-time 120 -X POST -H "Content-Type: application/json" -H "X-API-Key: password" -d @/tmp/test_simple.json http://localhost:9000/langgraph/complex-task | python3 -m json.tool 2>/dev/null
