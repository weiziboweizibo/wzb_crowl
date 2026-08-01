#!/usr/bin/env python3
"""Test LM Studio API"""
import urllib.request
import json

url = "http://localhost:1234/v1/chat/completions"
data = {
    "model": "qwen3.6",
    "messages": [{"role": "user", "content": "你好，请用一句话介绍自己"}],
    "max_tokens": 100,
    "temperature": 0.7,
}
req = urllib.request.Request(
    url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"}
)
try:
    resp = urllib.request.urlopen(req, timeout=60)
    result = json.loads(resp.read())
    print("Success!")
    print(json.dumps(result, ensure_ascii=False, indent=2))
except Exception as e:
    print(f"Error: {e}")
