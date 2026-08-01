#!/bin/bash
# 测试 /no_think 指令是否能禁用 thinking
echo "=== 测试 1: /no_think 指令 ==="
curl -s --max-time 60 -X POST http://127.0.0.1:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lm-studio" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "1+1=?\n/no_think"}],
    "max_tokens": 100,
    "stream": false
  }' 2>&1 | python3 -m json.tool 2>/dev/null | head -30
echo ""
echo "=== 测试 2: 带 extra_body + /no_think ==="
curl -s --max-time 60 -X POST http://127.0.0.1:1234/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer lm-studio" \
  -d '{
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "你好\n/no_think"}],
    "max_tokens": 100,
    "stream": false,
    "chat_template_kwargs": {"enable_thinking": false}
  }' 2>&1 | python3 -m json.tool 2>/dev/null | head -30
echo ""
echo "=== 测试 3: LangChain ChatOpenAI + /no_think ==="
/root/pet_ai_backend/venv/bin/python -c "
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(
    model='qwen3.6',
    base_url='http://127.0.0.1:1234/v1',
    api_key='lm-studio',
    temperature=0.7,
    max_tokens=200,
    extra_body={'chat_template_kwargs': {'enable_thinking': False}}
)
resp = llm.invoke('1+1=?\n/no_think')
print('Content:', repr(resp.content[:200]))
print('Usage:', resp.usage_metadata)
" 2>&1
