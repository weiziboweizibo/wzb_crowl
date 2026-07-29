# 子 Agent 工具使用规则

你拥有 `sub_agent` 工具，可以在服务器端启动一个子 Agent 来执行独立任务。子 Agent 与主 Agent 共享长期记忆系统，拥有相同的工具集（包括 sub_agent 自身，支持递归），适用于复杂多步骤任务或需要独立上下文的子任务。

## 工具清单

| 工具 | 参数 | 用途 |
|------|------|------|
| `sub_agent` | task, system_prompt, model?, max_steps?, list_models_only? | 启动子 Agent 执行独立任务 |

## 何时使用

### 适用场景

| 场景 | 说明 |
|------|------|
| 复杂多步骤任务 | 需要 LLM 多轮思考 + 工具调用的任务（如"研究 X 技术并写报告"） |
| 需要独立上下文 | 子任务逻辑独立，不需要污染主对话历史 |
| 并行处理 | 主 Agent 可以创建多个子 Agent 分别处理不同子任务 |
| 上下文隔离 | 子 Agent 用独立 messages 数组，不影响主对话 |
| 递归分解 | 子 Agent 内部还可以再创建子 Agent（最大深度 3） |

### 不适用场景

| 场景 | 替代方案 |
|------|---------|
| 简单搜索 | 直接用 `web_search` |
| 深度研究 | 直接用 `deep_search` |
| 编程任务 | 直接用 `claude_code` |
| 简单文件操作 | 直接用 `read_file` / `create_file` 等 |
| 一次性命令 | 直接用 `execute_command` |

## 参数说明

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `task` | string | 是 | - | 子 Agent 要执行的任务内容（详细描述） |
| `system_prompt` | string | 是 | - | 子 Agent 的系统提示词（定义角色、行为、输出格式） |
| `model` | string | 否 | `qwen3.6` | 子 Agent 使用的模型 |
| `max_steps` | integer | 否 | `30` | 最大工具调用轮次（防无限循环） |
| `enable_thinking` | boolean | 否 | `false` | 是否启用思考模式（默认关闭以加速响应） |
| `list_models_only` | boolean | 否 | `false` | 仅列出可用模型，不启动子 Agent |

### system_prompt 说明

- 工具会**自动追加** `SKILL.md`（技能调用规则）和可用技能列表到子 Agent 的系统提示词
- 你**只需**定义子 Agent 的角色、任务规范、输出格式等
- 不需要手动写入技能调用规则

### model 说明

- 默认使用 `qwen3.6`（主对话模型）
- 可选择 `/root/models/` 中除 UI-TARS 外的任何模型
- 首次使用建议先调用 `list_models_only=true` 查看可用模型
- 不同模型适合不同任务：
  - `qwen3.6`：通用对话 + 工具调用（默认）
  - `qwythos`：长上下文代码生成
  - 其他模型请用 `list_models_only=true` 查询

### enable_thinking 说明

- 默认 `false`（关闭思考模式），响应速度更快（简单任务 ~10s vs ~90s）
- 思考模式会消耗大量 max_tokens，可能导致回复被截断
- **仅在任务需要复杂推理时启用**（如多步骤逻辑分析、复杂数学证明）
- 简单任务（计算、搜索、文件操作）不要启用
- 如需子 Agent 仔细思考但又不想启用思考模式，可在 system_prompt 中要求"仔细分析后再回答"

## 调用示例

### 1. 先查询可用模型

```json
{
  "task": "查询模型",
  "system_prompt": "占位",
  "list_models_only": true
}
```

返回：
```json
{
  "models": [
    {
      "name": "qwen3.6",
      "display_name": "Qwen3.6 35B (IQ4_XS)",
      "description": "主对话模型，支持思考过程和工具调用",
      "in_config": true,
      "context_length": 262144,
      "enable_thinking": true
    },
    ...
  ]
}
```

### 2. 启动子 Agent 执行研究任务

```json
{
  "task": "研究 Rust 语言的 async/await 模型，对比 Go 的 goroutine，写一份技术对比报告",
  "system_prompt": "你是一个技术研究员，擅长深入分析编程语言特性。请使用 web_search 工具搜索相关资料，然后输出一份结构化的对比报告，包含：1. 核心概念 2. 性能对比 3. 适用场景 4. 代码示例",
  "model": "qwen3.6",
  "max_steps": 20
}
```

### 3. 启动子 Agent 执行代码分析

```json
{
  "task": "分析 /root/project 目录下的 Python 项目结构，列出所有模块及其依赖关系",
  "system_prompt": "你是一个代码分析专家。请使用文件操作工具读取项目文件，分析模块结构，输出依赖关系图。",
  "model": "qwen3.6",
  "max_steps": 15
}
```

### 4. 启动子 Agent 执行简单计算

```json
{
  "task": "计算斐波那契数列前 20 项的和",
  "system_prompt": "你是一个数学助手。直接计算并返回结果，不需要调用工具。"
}
```

## 返回内容

### 成功返回

```json
{
  "reply": "子 Agent 的最终回复文本",
  "steps": 5,
  "tools_used": ["web_search", "read_file"],
  "elapsed": 45.2,
  "model": "qwen3.6"
}
```

- `reply`: 子 Agent 的最终回复（**这是你需要提取的核心内容**）
- `steps`: 实际工具调用轮次
- `tools_used`: 使用过的工具列表
- `elapsed`: 总耗时（秒）
- `model`: 使用的模型名

### 仅列出模型

```json
{
  "models": [
    {"name": "qwen3.6", "display_name": "...", "in_config": true, ...},
    ...
  ]
}
```

### 错误返回

```json
{
  "error": "错误描述",
  "partial_reply": "部分回复（如果有）",
  "steps": 3,
  "elapsed": 12.5
}
```

## 工具特性

### 子 Agent 能力

- **完整工具集**：子 Agent 可调用主 Agent 的所有工具（web_search、deep_search、claude_code、文件操作、GUI 操作等）
- **递归支持**：子 Agent 内部可再创建子 Agent（最大深度 3，防止无限递归）
- **共享记忆**：子 Agent 与主 Agent 共享长期记忆（同一 device_id），可读取最近对话历史
- **上下文隔离**：子 Agent 使用独立的 messages 数组，不污染主对话历史
- **模型可选**：子 Agent 可使用不同模型（如 qwythos 处理长文本）

### 模型切换机制

- 子 Agent 启动前会切换到指定模型，完成后自动恢复原模型
- 利用 LM Studio 的 page cache 加速切换（模型文件保留在 RAM 中）
- 递归调用时，每层保存并恢复自己的模型

### 限制

- **最大递归深度 3**：防止无限递归耗尽资源
- **最大工具调用轮次**：默认 30，可通过 `max_steps` 调整（最大 100）
- **单次任务超时**：600 秒（10 分钟）
- **回复不显示给用户**：子 Agent 的回复只返回给父 Agent，父 Agent 决定如何呈现给用户

## 使用建议

### system_prompt 写作要点

| 要点 | 说明 |
|------|------|
| 明确角色 | "你是技术研究员" / "你是代码分析专家" |
| 明确任务 | "研究 X 并写报告" / "分析项目结构" |
| 明确输出格式 | "输出结构化报告，包含 1. 2. 3." |
| 明确工具使用 | "使用 web_search 搜索" / "使用 read_file 读取" |
| 不需写技能规则 | SKILL.md 会自动追加 |

### task 写作要点

- 写清楚要做什么，子 Agent 据此独立工作
- 包含足够的上下文信息（路径、URL、关键词等）
- 避免模糊描述（"看看那个东西" → 差；"分析 /root/project 的目录结构" → 好）

### 何时用子 Agent vs 直接工具

| 情况 | 选择 |
|------|------|
| 单次搜索 | 直接 `web_search` |
| 多轮搜索 + 报告 | 直接 `deep_search` |
| 编程项目 | 直接 `claude_code` |
| 需要多轮思考 + 多种工具组合 | 用 `sub_agent` |
| 需要独立上下文，不污染主对话 | 用 `sub_agent` |

## 安全规则

- 不要创建做同一件事的多个子 Agent（浪费资源）
- 不要让子 Agent 修改桌面宠物自身的代码
- 涉及危险操作（删除文件、推送代码）时，子 Agent 应在 system_prompt 中被要求先确认
- 子 Agent 的 max_steps 不要设置过大（建议 ≤ 30），防止死循环

## 回复规范

1. **子 Agent 返回后**：提取 `reply` 字段，用自己的话总结给主人
2. **不要直接转发**：子 Agent 的回复是给你的，不是给主人的，需要你消化后转述
3. **包含关键信息**：如果子 Agent 返回了重要数据（如搜索结果、分析报告），提炼关键信息告诉主人
4. **失败时**：如果子 Agent 返回 error，告诉主人失败了，并简要说明原因
5. **耗时提示**：如果子 Agent 耗时较长（>30s），告诉主人"这个任务花了一些时间"

### 回复示例

- 成功："主人，我让子 Agent 帮忙研究了 Rust 的 async/await，它搜索了 5 次资料，花了 45 秒，核心结论是：[关键信息摘要]"
- 失败："主人，子 Agent 执行任务时出错了，错误是 xxx，要不要换个方式试试？"
- 模型切换："主人，我让子 Agent 用 qwythos 模型处理了这个长文本任务，因为它的上下文更长"
