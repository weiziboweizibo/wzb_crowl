#!/bin/bash
# 测试 LangGraph load_skill 工具调用
echo "=== 测试: load_skill 工具调用 ==="
cat > /tmp/test_skill.json <<'EOF'
{
    "task": "请加载「联网搜索」技能，告诉我这个技能包含哪些工具。加载后直接回复技能内容摘要，不要执行搜索。",
    "max_steps": 5
}
EOF
RESULT=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: password" -d @/tmp/test_skill.json http://localhost:9000/langgraph/complex-task)
echo "$RESULT" | python3 -m json.tool 2>/dev/null || echo "$RESULT"
