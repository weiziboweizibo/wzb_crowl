#!/bin/bash
# 检查 LangGraph 端点是否已注册
echo "=== 检查 LangGraph 端点 ==="
curl -s --max-time 5 http://localhost:9000/openapi.json | grep -oE '"/langgraph[^"]*"' | sort -u

echo ""
echo "=== 检查 prompts/skills/sync 端点 ==="
curl -s --max-time 5 http://localhost:9000/openapi.json | grep -oE '"/prompts[^"]*"' | sort -u

echo ""
echo "=== 检查 langgraph_integration 模块 ==="
ls -la /root/pet_ai_backend/langgraph_integration/ 2>/dev/null

echo ""
echo "=== 检查 data/prompts 目录 ==="
ls -la /root/pet_ai_backend/data/prompts/ 2>/dev/null

echo ""
echo "=== 检查 LangGraph 依赖 ==="
python3 -c "import langgraph; print('langgraph version:', langgraph.__version__)" 2>&1
python3 -c "from langgraph.prebuilt import create_react_agent; print('create_react_agent: OK')" 2>&1
python3 -c "from langgraph.checkpoint.sqlite import SqliteSaver; print('SqliteSaver: OK')" 2>&1
python3 -c "from langchain_openai import ChatOpenAI; print('ChatOpenAI: OK')" 2>&1
