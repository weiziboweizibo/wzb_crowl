#!/bin/bash
# 测试 LM Studio 1234 端口推理（禁用 thinking）
echo "=== 测试 1: 简单推理（禁用 thinking） ==="
curl -s --max-time 60 -X POST http://127.0.0.1:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lm-studio" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "你好"}],
    "max_tokens": 100,
    "stream": false,
    "chat_template_kwargs": {"enable_thinking": false}
  }' 2>&1 | python3 -m json.tool 2>/dev/null | head -30
echo ""
echo "=== 测试 2: 带 extra_body ==="
curl -s --max-time 60 -X POST http://127.0.0.1:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lm-studio" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "1+1=?"}],
    "max_tokens": 50,
    "stream": false,
    "extra_body": {"chat_template_kwargs": {"enable_thinking": false}}
  }' 2>&1 | python3 -m json.tool 2>/dev/null | head -30
echo ""
echo "=== 测试 3: LangGraph 风格请求（LangChain ChatOpenAI） ==="
/root/pet_ai_backend/venv/bin/python -c "
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(
    model='qwen3.6',
    base_url='http://127.0.0.1:1234/v1',
    api_key='lm-studio',
    temperature=0.7,
    max_tokens=100,
    extra_body={'chat_template_kwargs': {'enable_thinking': False}}
)
resp = llm.invoke('你好')
print('Response:', resp.content[:200])
print('Usage:', resp.usage_metadata)
" 2>&1
