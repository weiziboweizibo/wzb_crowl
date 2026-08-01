#!/bin/bash
# LangGraph 端到端测试脚本
# 测试场景：
#   1. 健康检查
#   2. 简单对话（不调用工具）
#   3. 调用 load_skill 工具
#   4. 调用 web_search 工具
#   5. 任务状态查询
#   6. 提示词同步验证

# set -e  # 不使用，允许部分测试失败后继续

API_KEY="password"
BASE_URL="http://localhost:9000"
PASS=0
FAIL=0

log_pass() {
    echo "[PASS] $1"
    PASS=$((PASS + 1))
}

log_fail() {
    echo "[FAIL] $1"
    FAIL=$((FAIL + 1))
}

echo "=========================================="
echo "LangGraph 端到端测试"
echo "=========================================="
echo ""

# --------------------------------------------
# 测试 1: 健康检查
# --------------------------------------------
echo "--- 测试 1: 健康检查 ---"
HEALTH=$(curl -s --max-time 10 -H "X-API-Key: $API_KEY" "$BASE_URL/langgraph/health")
echo "响应: $HEALTH"
if echo "$HEALTH" | grep -q '"status":"ok"' && echo "$HEALTH" | grep -q '"available_tools":24'; then
    log_pass "健康检查通过，24 个工具可用"
else
    log_fail "健康检查失败"
fi
echo ""

# --------------------------------------------
# 测试 2: 简单对话（不调用工具）
# --------------------------------------------
echo "--- 测试 2: 简单对话（不调用工具） ---"
cat > /tmp/test_simple.json <<'EOF'
{
    "task": "请用一句话介绍你自己",
    "max_steps": 3
}
EOF
SIMPLE=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" -d @/tmp/test_simple.json "$BASE_URL/langgraph/complex-task")
echo "响应: $(echo "$SIMPLE" | head -c 500)"
if echo "$SIMPLE" | grep -q '"status":"completed"' && echo "$SIMPLE" | grep -q '"result"'; then
    log_pass "简单对话通过"
else
    log_fail "简单对话失败"
fi
echo ""

# --------------------------------------------
# 测试 3: 调用 load_skill 工具
# --------------------------------------------
echo "--- 测试 3: 调用 load_skill 工具 ---"
cat > /tmp/test_skill.json <<'EOF'
{
    "task": "请加载「联网搜索」技能，告诉我这个技能包含哪些工具。加载后直接回复技能内容摘要，不要执行搜索。",
    "max_steps": 5
}
EOF
SKILL=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" -d @/tmp/test_skill.json "$BASE_URL/langgraph/complex-task")
echo "响应: $(echo "$SKILL" | head -c 800)"
if echo "$SKILL" | grep -q '"status":"completed"'; then
    log_pass "load_skill 工具调用通过"
else
    log_fail "load_skill 工具调用失败"
fi
# 提取 thread_id 用于状态查询
THREAD_ID=$(echo "$SKILL" | python3 -c "import sys, json; d=json.load(sys.stdin); print(d.get('thread_id', ''))" 2>/dev/null)
echo "thread_id: $THREAD_ID"
echo ""

# --------------------------------------------
# 测试 4: 调用 web_search 工具
# --------------------------------------------
echo "--- 测试 4: 调用 web_search 工具 ---"
cat > /tmp/test_search.json <<'EOF'
{
    "task": "请用 web_search 工具搜索「今天日期」，然后告诉我今天是几月几号。",
    "max_steps": 5
}
EOF
SEARCH=$(curl -s --max-time 300 -X POST -H "Content-Type: application/json" -H "X-API-Key: $API_KEY" -d @/tmp/test_search.json "$BASE_URL/langgraph/complex-task")
echo "响应: $(echo "$SEARCH" | head -c 800)"
if echo "$SEARCH" | grep -q '"status":"completed"'; then
    log_pass "web_search 工具调用通过"
else
    log_fail "web_search 工具调用失败"
fi
echo ""

# --------------------------------------------
# 测试 5: 任务状态查询
# --------------------------------------------
echo "--- 测试 5: 任务状态查询 ---"
if [ -n "$THREAD_ID" ]; then
    STATUS=$(curl -s --max-time 10 -H "X-API-Key: $API_KEY" "$BASE_URL/langgraph/status/$THREAD_ID")
    echo "响应: $(echo "$STATUS" | head -c 500)"
    if echo "$STATUS" | grep -q '"thread_id"'; then
        log_pass "任务状态查询通过"
    else
        log_fail "任务状态查询失败"
    fi
else
    log_fail "任务状态查询失败（无 thread_id）"
fi
echo ""

# --------------------------------------------
# 测试 6: 提示词同步验证
# --------------------------------------------
echo "--- 测试 6: 提示词同步验证 ---"
SKILLS_LIST=$(curl -s --max-time 10 -H "X-API-Key: $API_KEY" "$BASE_URL/prompts/skills")
echo "响应: $(echo "$SKILLS_LIST" | head -c 500)"
SKILL_COUNT=$(echo "$SKILLS_LIST" | python3 -c "import sys, json; d=json.load(sys.stdin); print(len(d.get('skills', [])))" 2>/dev/null || echo "0")
if [ "$SKILL_COUNT" -ge 9 ]; then
    log_pass "提示词同步验证通过（$SKILL_COUNT 个 skill）"
else
    log_fail "提示词同步验证失败（仅 $SKILL_COUNT 个 skill）"
fi
echo ""

# --------------------------------------------
# 测试 7: 工具列表查询
# --------------------------------------------
echo "--- 测试 7: LangGraph 工具列表查询 ---"
TOOLS=$(curl -s --max-time 10 -H "X-API-Key: $API_KEY" "$BASE_URL/langgraph/tools")
TOOL_COUNT=$(echo "$TOOLS" | python3 -c "import sys, json; d=json.load(sys.stdin); print(len(d.get('tools', [])))" 2>/dev/null || echo "0")
echo "工具数量: $TOOL_COUNT"
if [ "$TOOL_COUNT" -ge 20 ]; then
    log_pass "工具列表查询通过（$TOOL_COUNT 个工具）"
else
    log_fail "工具列表查询失败（仅 $TOOL_COUNT 个工具）"
fi
echo ""

# --------------------------------------------
# 汇总
# --------------------------------------------
echo "=========================================="
echo "测试汇总: $PASS 通过, $FAIL 失败"
echo "=========================================="
exit $FAIL
