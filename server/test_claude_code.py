"""测试 claude_code 工具调用翻译逻辑

发送一个会触发 claude_code 工具的聊天消息，
验证服务器不再返回 "Unknown tool: claude_code" 错误，
而是返回有意义的错误（如客户端未连接）或成功结果。
"""
import requests
import json
import sys
import time

SERVER = "http://XXX.XX.XX.XX:9000"
API_KEY = "password"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json",
    "X-Device-Id": "default-device",  # 与桌面客户端连接的 device_id 一致
}

# 发送一个明确要求使用 claude_code 工具的消息
payload = {
    "message": "请使用 claude_code 工具在 C:/test-project 目录创建一个简单的 hello.txt 文件",
    "enable_tools": True,
}

print(f"[TEST] 发送聊天消息到 {SERVER}/chat/action")
print(f"[TEST] 消息: {payload['message']}")
print(f"[TEST] 等待服务器响应（可能需要 30-60 秒）...")

try:
    response = requests.post(
        f"{SERVER}/chat/action",
        headers=headers,
        json=payload,
        stream=True,
        timeout=120,
    )

    print(f"[TEST] HTTP 状态码: {response.status_code}")

    full_response = []
    for line in response.iter_lines(decode_unicode=True):
        if not line:
            continue
        if line.startswith("data: "):
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break
            try:
                data = json.loads(data_str)
                # SSE 事件字段：type / tool_calling / tool_result / reply_chunk / reply
                tool_calling = data.get("tool_calling")
                tool_result = data.get("tool_result")
                reply_chunk = data.get("reply_chunk")
                reply = data.get("reply")
                event_type = data.get("type", "")

                if tool_calling:
                    args_str = json.dumps(data.get("args", {}), ensure_ascii=False)[:200]
                    print(f"[TEST] 工具调用开始: {tool_calling}({args_str})")
                elif tool_result is not None:
                    result_str = json.dumps(tool_result, ensure_ascii=False)
                    tool_name = data.get("tool_name", "")
                    print(f"[TEST] 工具调用结果 [{tool_name}]: {result_str[:500]}")
                    # 检查是否包含 "Unknown tool" 错误
                    if "Unknown tool" in result_str:
                        print("[TEST] ❌ 失败：仍然返回 'Unknown tool' 错误！")
                        sys.exit(1)
                    elif "未连接" in result_str or "未通过 WebSocket" in result_str:
                        print("[TEST] ✅ 翻译逻辑正常：返回客户端未连接错误（而非 Unknown tool）")
                    elif "claude_create_session" in result_str or "claude_send_message" in result_str:
                        print("[TEST] ✅ 翻译逻辑正常：成功翻译为客户端工具调用")
                    elif "项目路径不存在" in result_str or "timeout" in result_str.lower():
                        print("[TEST] ✅ 翻译逻辑正常：客户端收到了翻译后的工具调用并返回业务错误")
                elif reply_chunk:
                    full_response.append(reply_chunk)
                elif reply:
                    full_response.append(reply)
                    print(f"[TEST] 完整回复: {reply[:200]}")
                elif event_type == "error":
                    print(f"[TEST] ❌ 错误事件: {data}")
                elif event_type == "done":
                    print(f"[TEST] 完成")
                    break
            except json.JSONDecodeError:
                pass

    print(f"\n[TEST] 完整回复: {''.join(full_response)[:500]}")
    print("[TEST] 测试完成")

except requests.exceptions.Timeout:
    print("[TEST] ❌ 请求超时")
    sys.exit(1)
except Exception as e:
    print(f"[TEST] ❌ 异常: {type(e).__name__}: {e}")
    sys.exit(1)
