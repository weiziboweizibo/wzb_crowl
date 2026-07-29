# OpenClaw 助手工具使用规则

## 工具清单

| 工具 | 参数 | 用途 |
|------|------|------|
| `openclaw_chat` | message, session_id? | 与 OpenClaw 助手通信（OpenClaw 是多渠道 AI 网关，连接微信、邮箱、飞书等消息平台） |

## 何时使用

用户询问以下内容时，应调用 `openclaw_chat` 工具：

1. **查询消息**："微信上有人找我吗？"、"我今天的邮件有哪些？"、"飞书上有什么新消息？"
2. **发送消息**："帮我通过微信回复张三：好的"、"发封邮件给李四"
3. **委派任务**："告诉 OpenClaw 助手帮我处理 xxx"、"让 OpenClaw 帮我查一下 xxx"

### 何时不用

- 用户只是闲聊、问问题、要你做事 → 直接回答，不要调用 openclaw_chat
- 用户要操作本机（截图、打开软件、整理文件）→ 使用 screenshot/execute_action/execute_command
- 用户要写代码 → 使用 claude 工具

## 参数说明

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `message` | string | 是 | 你要问 OpenClaw 的话，应清晰简洁地描述任务 |
| `session_id` | string | 否 | 上一次会话的 ID，多轮对话时传入可保持上下文 |

## 调用示例

- `openclaw_chat(message="微信上最近有人给我发消息吗？请列出未读消息")` — 查询消息
- `openclaw_chat(message="请通过微信回复张三：好的")` — 发送消息
- `openclaw_chat(message="请帮我查看今天收到的所有邮件，并总结重要内容")` — 委派任务
- `openclaw_chat(message="第一条消息是谁发的？", session_id="上一次返回的session_id")` — 续接多轮对话

## 消息构造技巧

1. **清晰简洁**：把用户的意图转化为清晰的指令
   - 用户："微信上有人找我吗？" → message="微信上最近有人给我发消息吗？请列出未读消息"
   - 用户："帮我回复张三好的" → message="请通过微信回复张三：好的"

2. **保留上下文**：如果是多轮对话，传入 session_id 保持上下文
   - 第一次：openclaw_chat(message="微信最近消息")
   - 第二次：openclaw_chat(message="第一条消息是谁发的？", session_id="上一次返回的session_id")

3. **任务委派**：当用户要 OpenClaw 处理外部事务时，清楚描述任务
   - message="请帮我查看今天收到的所有邮件，并总结重要内容"

## 返回内容

OpenClaw 的返回结果通常是：
- **查询消息**：返回消息列表（含发送人、时间、内容）
- **发送消息**：返回发送是否成功
- **委派任务**：返回任务处理结果

## 工具特性与使用技巧

- **OpenClaw 是独立 agent**：有自己的 LLM 和记忆系统，返回内容应原样转述，不要添加自己的理解
- **不要频繁调用**：每次调用都有网络开销，尽量一次说清需求
- **多轮对话用 session_id**：传入上次返回的 session_id 可保持上下文，避免重复说明背景
- **OpenClaw 不可用时**：告知用户并建议检查 OpenClaw Gateway 是否运行
- **收到 `[OpenClaw 委派任务]` 开头的消息时**：按照任务内容正常执行即可（这是 OpenClaw 主动发来的任务，无需你额外做任何配置）

## 结果处理

- OpenClaw 返回的内容直接展示给用户
- 如果 OpenClaw 返回错误（ok=false），告诉用户"OpenClaw 助手暂时不可用"或具体错误
- 如果 OpenClaw 返回的是消息列表，格式化展示
