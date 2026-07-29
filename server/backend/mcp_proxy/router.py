"""MCP WebSocket 回调 FastAPI 路由

端点：
    WS   /ws/mcp              — 客户端 WebSocket 连接端点
    GET  /mcp/tools           — 列出可用工具
    POST /mcp/call/{tool_name} — 同步调用工具（用于测试）

注意：本路由不使用 prefix，所有路径在端点定义中完整声明，
以便 WebSocket 端点 /ws/mcp 能被 APIKeyMiddleware 识别（通过 /ws/ 前缀走 query 参数认证）。

WebSocket 协议：
    服务器 → 客户端：
        {"type": "mcp_call", "call_id": "...", "tool": "...", "args": {...},
         "timestamp": ..., "hmac": "..."}
    客户端 → 服务器：
        {"type": "mcp_result", "call_id": "...", "result": {...}}
        {"type": "heartbeat", "device_id": "...", "timestamp": ...}

认证：
    WebSocket 通过 query 参数 api_key 验证（由 APIKeyMiddleware 处理）
    工具调用通过 HMAC 签名验证（防止伪造）
"""
import sys
import time
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import APIRouter, Request, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

# 确保能 import 主后端 config
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config as cfg
from safety import get_logger
from mcp_proxy.websocket_manager import get_connection_manager

logger = get_logger("mcp_proxy.router")

# 注意：不使用 prefix，路径在端点定义中完整声明
router = APIRouter(tags=["mcp"])


# ============================================
# MCP 工具定义（从 legacy/backend/mcp/desktop_action_server.py 迁移）
# ============================================
MCP_TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "screenshot",
            "description": "截取当前全屏，返回 base64 PNG 图片和尺寸。用于视觉理解屏幕内容。每次执行动作前应先截图。",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_action",
            "description": (
                "给 UI-TARS 发送自然语言指令，由 UI-TARS 决定具体的点击坐标/输入内容/快捷键等动作并自动执行。"
                "参数 instruction 可以是单步操作，也可以是多步合并的任务描述，"
                "如 '点击记事本图标'、'在输入框中输入 Hello World'、"
                "'帮我打开记事本，输入 Hello，然后按 Ctrl+S 保存'。"
                "UI-TARS 会自动看当前屏幕，把多步任务拆分为多个动作并顺序执行，以减少工具调用次数和 token 消耗。"
                "调用此工具前应先调用 screenshot 获取屏幕尺寸信息。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "instruction": {
                        "type": "string",
                        "description": "自然语言指令，描述要执行的单步或多步操作。复杂任务建议合并为一句话，如'打开记事本，输入Hello，保存'"
                    }
                },
                "required": ["instruction"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "execute_command",
            "description": (
                "在终端中执行命令行指令并返回输出结果。适用于文件操作、系统信息查询、程序运行等非 GUI 任务。"
                "例如：'dir C:\\Users'、'ipconfig'、'echo Hello > test.txt'、'python script.py'。"
                "注意：此工具执行的是命令行命令，不能点击或操作 GUI 界面；需要操作 GUI 时请使用 execute_action。"
                "涉及删除文件/格式化/关机等危险操作时，会先征询主人确认。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "要执行的命令行指令，如 'dir'、'ipconfig'、'echo Hello'"
                    },
                    "shell": {
                        "type": "string",
                        "enum": ["cmd", "powershell"],
                        "description": "使用的终端类型：cmd（默认）或 powershell",
                        "default": "cmd"
                    },
                    "timeout": {
                        "type": "integer",
                        "description": "命令执行超时时间（秒），默认 30 秒。长时间运行的命令可适当增大。",
                        "default": 30
                    }
                },
                "required": ["command"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取本地文件内容。支持文本文件和二进制文件（二进制返回 base64）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "文件路径（相对或绝对）"},
                    "max_lines": {"type": "integer", "description": "最大读取行数（0 表示全部）", "default": 0},
                    "encoding": {"type": "string", "description": "文本编码", "default": "utf-8"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_directory",
            "description": "列出目录下的文件和子目录。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "目录路径"},
                    "pattern": {"type": "string", "description": "glob 匹配模式（如 *.py）", "default": "*"}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "创建新文件并写入内容。如果文件已存在会被覆盖。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "文件路径"},
                    "content": {"type": "string", "description": "文件内容"}
                },
                "required": ["path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "编辑文件：把文件中的 old_string 替换为 new_string。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "文件路径"},
                    "old_string": {"type": "string", "description": "要替换的字符串"},
                    "new_string": {"type": "string", "description": "替换后的字符串"}
                },
                "required": ["path", "old_string", "new_string"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "删除文件或空目录。需要 confirm=true 才会真正执行。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "要删除的路径"},
                    "confirm": {"type": "boolean", "description": "确认删除", "default": False}
                },
                "required": ["path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "parse_document",
            "description": "解析本地文档（PDF/Word/Excel/PPT/HTML 等）并返回 Markdown 文本。底层优先上传至服务器使用 docling/MinerU 解析。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "本地文档文件路径（绝对路径或相对路径）"},
                    "backend": {"type": "string", "enum": ["auto", "mineru", "docling"], "description": "解析后端：auto（MinerU优先，失败回退docling）/ mineru / docling", "default": "auto"}
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill",
            "description": "加载技能文件（skill/*.md），返回技能内容供 LLM 使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "技能名称（不带扩展名）"}
                },
                "required": ["name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "deep_search",
            "description": (
                "深度联网搜索工具。调用后由 gemma-search 辅助模型接管搜索任务：\n"
                "1. gemma 会用不同关键词多次调用 SearXNG（最多 64 条/次），自动排除本轮已搜过的 URL\n"
                "2. 当 gemma 认为信息充足时，会写一份结构化报告（含数据、规格、来源 URL）\n"
                "3. 返回报告给主模型直接使用\n\n"
                "本工具适用于：需要详细资料、规格参数、价格、最新资讯、对比分析等复杂查询。\n"
                "对于简单事实查询也可使用，gemma 会自行判断搜索轮次。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索查询关键词（自然语言描述想查什么即可，gemma 会自行拆分为多个搜索关键词）",
                    },
                    "language": {
                        "type": "string",
                        "description": "搜索语言代码，如 zh-CN、en、ja，默认 zh-CN",
                        "default": "zh-CN",
                    },
                    "max_rounds": {
                        "type": "integer",
                        "description": "gemma 最大搜索轮次（每次可调用一次 SearXNG），默认 8，范围 1-8",
                        "default": 8,
                        "minimum": 1,
                        "maximum": 8,
                    },
                    "results_per_search": {
                        "type": "integer",
                        "description": "每次 SearXNG 搜索返回结果数（1-64），默认 32",
                        "default": 32,
                        "minimum": 1,
                        "maximum": 64,
                    },
                },
                "required": ["query"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "通过 SearXNG 进行联网搜索，返回搜索结果摘要（标题、URL、摘要片段、来源引擎）。\n"
                "本工具在服务器端执行（直接调用服务器本地的 SearXNG 实例），不会回调客户端。\n\n"
                "### 查询关键词写法（决定搜索准确率的关键）\n"
                "不要用自然语言原句搜索！要把问题改写成短关键词：\n"
                '- 错误：query="2026年最好的开源向量数据库有哪些"\n'
                '- 正确：query="best open source vector database 2026"\n'
                '- 错误：query="NVIDIA RTX 5090的官方建议售价是多少"\n'
                '- 正确：query="RTX 5090 MSRP price official"\n\n'
                "适用场景：简单的实时信息查询，如新闻、天气、股票、产品信息等。\n"
                "对于需要详细资料、规格参数、对比分析等复杂查询，建议使用 deep_search 工具。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "搜索关键词（短关键词，不是自然语言原句）。"
                            "支持搜索引擎语法：site:github.com、filetype:pdf 等。"
                            "中文搜索用中文关键词，国际资料用英文关键词。"
                        ),
                    },
                    "categories": {
                        "type": "string",
                        "description": "搜索类别，如 general（通用）、images（图片）、news（新闻）、it（IT）、science（科学）等",
                        "default": "general",
                    },
                    "language": {
                        "type": "string",
                        "description": "搜索语言代码，如 zh-CN（中文）、en（英文）、ja（日文）等",
                        "default": "zh-CN",
                    },
                    "time_range": {
                        "type": "string",
                        "enum": ["", "day", "month", "year"],
                        "description": "时间范围过滤：空（不限）、day（一天内）、month（一个月内）、year（一年内）",
                        "default": "",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "返回结果最大条数（1-64），默认 5。简单查询 3-5 条够用，复杂查询最多 10 条",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 64,
                    },
                    "engines": {
                        "type": "string",
                        "description": (
                            "指定搜索引擎（逗号分隔），默认使用 bing,baidu,duckduckgo,wikipedia,brave。"
                            "可选：bing, baidu, duckduckgo, wikipedia, brave, google 等。"
                            "通常不需要指定，使用默认即可。"
                        ),
                        "default": "",
                    },
                },
                "required": ["query"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "claude_code",
            "description": (
                "调用 Claude Code（cc-haha 封装）完成大型项目任务，如实现完整功能、修复复杂 bug、重构代码等。"
                "适用于需要多轮对话和文件操作的大型编程任务。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {"type": "string", "description": "项目根目录"},
                    "message": {"type": "string", "description": "任务描述"},
                    "session_id": {"type": "string", "description": "已有会话 ID（可选，用于续接）"}
                },
                "required": ["project_path", "message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "openclaw_chat",
            "description": (
                "与 OpenClaw 助手通信（OpenClaw 是多渠道 AI 网关，连接微信、邮箱、飞书等消息平台）。"
                "适用场景：\n"
                "- 查询消息：'微信上有人找我吗？'、'我今天的邮件有哪些？'、'飞书上有什么新消息？'\n"
                "- 发送消息：'帮我通过微信回复张三：好的'、'发封邮件给李四'\n"
                "- 委派任务：'告诉 OpenClaw 助手帮我处理 xxx'、'让 OpenClaw 帮我查一下 xxx'\n"
                "OpenClaw 是独立 agent，有自己的 LLM 和记忆系统，返回内容应原样转述。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "你要问 OpenClaw 的话，应清晰简洁地描述任务",
                    },
                    "session_id": {
                        "type": "string",
                        "description": "上一次会话的 ID（可选，多轮对话时传入可保持上下文）",
                    },
                },
                "required": ["message"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": (
                "创建定时任务（任务编排工具）。"
                "当用户要求在指定时间执行某项操作时使用此工具，例如：\n"
                "- '今天下午5点提醒我赶飞机'\n"
                "- '明天早上8点查一下天气'\n"
                "- '3小时后搜索最新新闻'\n\n"
                "工具会将任务保存下来，到了指定时间自动执行（调用模型完成任务）。\n"
                "可以创建多个不同时间和内容的任务。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": (
                            "任务内容：到时间后要执行的操作描述。"
                            "应包含足够的上下文让后台执行的模型能理解任务。"
                            "例如：'提醒主人下午6点要赶飞机，请生成一条提醒消息'"
                        ),
                    },
                    "scheduled_time": {
                        "type": "string",
                        "description": (
                            "任务执行时间，格式为 '年/月/日/时/分/秒'。"
                            "例如：2026/7/22/17/00/00 表示 2026年7月22日17点0分0秒。"
                            "时区为北京时间（UTC+8）。"
                            "也可以用 '时/分/秒' 格式表示今天的指定时间，如 '17/00/00'。"
                        ),
                    },
                    "title": {
                        "type": "string",
                        "description": "任务标题（简短描述，用于前端任务列表显示）",
                    },
                },
                "required": ["content", "scheduled_time"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": (
                "查看当前所有任务（定时任务/待办任务）。"
                "返回任务列表，包含每个任务的时间、内容、状态（pending/running/succeeded/failed/cancelled）。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["", "pending", "running", "succeeded", "failed", "cancelled"],
                        "description": "按状态过滤（空字符串=全部）",
                        "default": "",
                    },
                },
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "cancel_task",
            "description": "取消一个尚未执行的定时任务（只有 pending 状态的任务可以取消）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "string",
                        "description": "要取消的任务 ID（从 list_tasks 获取）",
                    },
                },
                "required": ["task_id"],
            },
        }
    },
    # ===== 浏览器自动化工具（通过 WebSocket 转发到客户端） =====
    {
        "type": "function",
        "function": {
            "name": "browser_use_run_task",
            "description": (
                "使用 AI 自主操作浏览器完成复杂任务。browser-use 是一个基于 LLM 的浏览器自动化 Agent，"
                "能够像人一样浏览网页、点击按钮、填写表单、提取内容、跨页面完成多步任务。\n\n"
                "适用场景：\n"
                "- 在购物网站比价：'帮我对比三款手机的价格并给出建议'\n"
                "- 填写表单：'帮我在这个招聘网站上投递简历'\n"
                "- 信息收集：'查找 browser-use 的 GitHub star 数量'\n"
                "- 自动化测试：'测试这个登录页面的功能是否正常'\n"
                "- 数据提取：'提取这个商品列表页所有商品的名称和价格'\n\n"
                "工作流程：\n"
                "  1. 启动浏览器（Chromium）\n"
                "  2. LLM 分析任务并制定计划\n"
                "  3. 自动执行浏览器操作（点击/输入/滚动等）\n"
                "  4. 完成任务后返回最终结果\n\n"
                "注意：\n"
                "- 此工具执行时间较长（通常 30s-5min），适合复杂多步任务\n"
                "- 任务描述越具体，效果越好（如指定网站、明确目标）\n"
                "- 默认非无头模式（可见浏览器窗口），便于观察；如需后台运行可设 headless=true\n"
                "- LLM 复用本地 LM Studio（qwen3.6），无需联网或额外 API Key"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": (
                            "自然语言任务描述，应明确目标。例如：\n"
                            "- '打开 github.com 搜索 browser-use 并告诉我 star 数量'\n"
                            "- '访问 jd.com 搜索「机械键盘」并对比前三个商品的价格'\n"
                            "- '在 baidu.com 搜索「今天北京天气」并提取天气信息'"
                        ),
                    },
                    "start_url": {
                        "type": "string",
                        "description": "（可选）起始 URL。如指定，Agent 会先打开此页面再执行任务。如未指定，Agent 会自行决定从何处开始。",
                        "default": "",
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "（可选）最大执行步数，默认 50。简单任务可设 15-20，复杂任务可设 80-100，最大 200。",
                        "default": 50,
                        "minimum": 1,
                        "maximum": 200,
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "（可选）是否无头模式（不显示浏览器窗口）。默认 false 便于观察调试，后台任务建议 true。",
                        "default": False,
                    },
                    "timeout_seconds": {
                        "type": "integer",
                        "description": "（可选）单次任务超时秒数，默认 300（5分钟）。复杂任务（max_steps>50）建议 600-900，最大 1800。",
                        "default": 300,
                        "minimum": 30,
                        "maximum": 1800,
                    },
                },
                "required": ["task"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "browser_use_quick_extract",
            "description": (
                "快速打开指定 URL 并提取页面上的结构化内容。是 browser_use_run_task 的便捷封装，"
                "适合「已知 URL + 已知要提取什么」的简单场景。\n\n"
                "适用场景：\n"
                "- 提取商品价格：url='https://item.jd.com/123.html', query='商品名称、价格、库存状态'\n"
                "- 提取文章正文：url='https://example.com/article', query='文章标题、作者、正文内容'\n"
                "- 提取联系方式：url='https://company.com/about', query='客服电话、邮箱、地址'\n\n"
                "与 browser_use_run_task 的区别：\n"
                "- 自动设置 start_url，无需在 task 中描述\n"
                "- 默认无头模式（headless=true），不弹窗\n"
                "- 默认 max_steps=15，更快返回\n"
                "- 任务描述已自动构造，调用方只需提供 url 和 query"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要打开并提取内容的页面 URL（必须包含 http:// 或 https://）",
                    },
                    "query": {
                        "type": "string",
                        "description": "要提取的内容描述，越具体越好。如'商品价格和库存'、'文章正文和发布日期'。",
                    },
                    "max_steps": {
                        "type": "integer",
                        "description": "（可选）最大执行步数，默认 15。",
                        "default": 15,
                        "minimum": 1,
                        "maximum": 100,
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "（可选）是否无头模式，默认 true。",
                        "default": True,
                    },
                },
                "required": ["url", "query"],
            },
        }
    },
    # ===== OfficeCLI 工具（通过 WebSocket 转发到客户端） =====
    {
        "type": "function",
        "function": {
            "name": "office_cli",
            "description": (
                "通过 OfficeCLI 操作 Office 文档（.docx/.xlsx/.pptx）：创建、查看、编辑、查询、批量操作等。"
                "OfficeCLI 是 AI 友好的 CLI，无需安装 Office，支持 L1 读取/L2 DOM 编辑/L3 原始 XML 三层策略。"
                "详细用法请参考 legacy/OfficeCLI-main/SKILL.md（官方 skill 文档）。"
                "常用命令：create / view / get / set / add / remove / move / swap / query / validate / batch / help。"
                "首次使用或不确定属性名时，优先调用 'help <format> <element>' 查询 schema。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": (
                            "完整的 officecli 命令参数（不含可执行文件名本身），例如：\n"
                            "  create report.docx\n"
                            "  view report.docx outline\n"
                            "  get report.docx /body/p[1] --depth 2 --json\n"
                            "  set data.xlsx /Sheet1/A1 --prop value=Name --prop bold=true\n"
                            "  add slides.pptx /slide[1] --type shape --prop text=Hello --prop x=2cm --prop y=5cm\n"
                            "  query report.docx 'paragraph[style=Normal]'\n"
                            "  validate report.docx\n"
                            "  help docx paragraph\n"
                            "  batch data.xlsx --commands '[{\"command\":\"set\",\"path\":\"/Sheet1/A1\",\"props\":{\"value\":\"Done\"}}]'\n"
                            "注意：路径中的 [N] 索引无需额外引号（本工具不经过 shell）"
                        )
                    },
                    "workdir": {
                        "type": "string",
                        "description": "工作目录（可选，默认为项目根目录）。officecli 会在该目录下解析相对文件路径",
                        "default": ""
                    }
                },
                "required": ["command"]
            }
        }
    },
    # ===== Claude Code 查询类工具（不涉及模型调度，直接通过 WebSocket 转发） =====
    {
        "type": "function",
        "function": {
            "name": "claude_list_sessions",
            "description": (
                "列出所有 Claude Code 会话。返回每个会话的 ID、项目路径、标题、"
                "创建时间、修改时间、消息数等信息。可选过滤特定项目的会话。"
                "用于查看历史会话、选择要续接的会话。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "可选，仅列出指定项目的会话"
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "claude_get_session_content",
            "description": (
                "获取指定 Claude Code 会话的内容（消息历史）。包括用户消息、Claude 回复、工具调用摘要等。"
                "用于查看会话进度、了解之前做了什么。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "session_id": {
                        "type": "string",
                        "description": "会话 ID"
                    },
                    "project_path": {
                        "type": "string",
                        "description": "项目工作目录"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "可选，返回最近 N 条消息（默认 50，最大 500）",
                        "default": 50
                    }
                },
                "required": ["session_id", "project_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "claude_get_file_changes",
            "description": (
                "获取项目文件的修改内容（git diff）。列出所有相对于 HEAD 的修改文件，"
                "可选返回完整 diff 内容。用于查看 Claude 修改了哪些文件、具体改了什么。"
                "项目必须是 git 仓库且至少有一次提交。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "项目工作目录（必须是 git 仓库）"
                    },
                    "detail": {
                        "type": "boolean",
                        "description": "是否返回完整 diff 内容（默认 true，false 则只返回文件列表）",
                        "default": True
                    }
                },
                "required": ["project_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "claude_get_active_session",
            "description": (
                "获取当前活跃的 Claude Code 会话信息。活跃会话是最近通过 claude_code 工具创建的会话"
                "（进程内存中记录）。可用于查询当前是否有正在进行的任务。"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "project_path": {
                        "type": "string",
                        "description": "可选，指定项目路径查询其活跃会话；不提供则返回所有活跃会话"
                    }
                }
            }
        }
    },
]


def list_tool_names() -> List[str]:
    """列出所有工具名"""
    return [t["function"]["name"] for t in MCP_TOOL_SCHEMAS]


def get_tool_schema(name: str) -> Optional[Dict[str, Any]]:
    """获取指定工具的 schema"""
    for t in MCP_TOOL_SCHEMAS:
        if t["function"]["name"] == name:
            return t
    return None


# ============================================
# 工具名近似匹配（容错处理）
# ============================================
# 模型有时会输出近似工具名（如 web-search / webSearch / WebSearch / search_web），
# 这里维护一个常见别名 → 标准工具名的映射，提升工具调用成功率。
_TOOL_NAME_ALIASES: Dict[str, str] = {
    # web_search 别名
    "web-search": "web_search",
    "websearch": "web_search",
    "web_search_engine": "web_search",
    "search_web": "web_search",
    "search": "web_search",
    "google": "web_search",
    "google_search": "web_search",
    "bing_search": "web_search",
    "internet_search": "web_search",
    "online_search": "web_search",
    # deep_search 别名
    "deep-search": "deep_search",
    "deepsearch": "deep_search",
    "deep_web_search": "deep_search",
    "research": "deep_search",
    "deep_research": "deep_search",
    # load_skill 别名
    "load-skill": "load_skill",
    "loadskill": "load_skill",
    "skill": "load_skill",
    "get_skill": "load_skill",
    "use_skill": "load_skill",
    # claude_code 别名
    "claude-code": "claude_code",
    "claudecode": "claude_code",
    "claude": "claude_code",
    "call_claude": "claude_code",
    "claude_call": "claude_code",
    # claude_create_session / claude_send_message 在服务器端统一为 claude_code 入口
    "claude_create_session": "claude_code",
    "claude-create-session": "claude_code",
    "claudecreate": "claude_code",
    "create_claude_session": "claude_code",
    "claude_send_message": "claude_code",
    "claude-send-message": "claude_code",
    "claude_send": "claude_code",
    "send_claude_message": "claude_code",
    "claude_message": "claude_code",
    # claude_list_sessions 别名
    "claude-list-sessions": "claude_list_sessions",
    "claude_listsessions": "claude_list_sessions",
    "list_claude_sessions": "claude_list_sessions",
    "claude_sessions": "claude_list_sessions",
    # claude_get_session_content 别名
    "claude-get-session-content": "claude_get_session_content",
    "claude_session_content": "claude_get_session_content",
    "get_claude_session": "claude_get_session_content",
    # claude_get_file_changes 别名
    "claude-get-file-changes": "claude_get_file_changes",
    "claude_file_changes": "claude_get_file_changes",
    "get_file_changes": "claude_get_file_changes",
    "claude_diff": "claude_get_file_changes",
    # claude_get_active_session 别名
    "claude-get-active-session": "claude_get_active_session",
    "claude_active_session": "claude_get_active_session",
    "get_active_session": "claude_get_active_session",
    # browser_use_run_task 别名
    "browser-use-run-task": "browser_use_run_task",
    "browser_use": "browser_use_run_task",
    "browser_run": "browser_use_run_task",
    "browser_run_task": "browser_use_run_task",
    "browser_task": "browser_use_run_task",
    "browser_automation": "browser_use_run_task",
    # browser_use_quick_extract 别名
    "browser-use-quick-extract": "browser_use_quick_extract",
    "browser_extract": "browser_use_quick_extract",
    "browser_quick_extract": "browser_use_quick_extract",
    "quick_extract": "browser_use_quick_extract",
    "extract_url": "browser_use_quick_extract",
    # office_cli 别名
    "office-cli": "office_cli",
    "officecli": "office_cli",
    "office": "office_cli",
    "office_tool": "office_cli",
    # execute_command 别名
    "execute-command": "execute_command",
    "executecommand": "execute_command",
    "run_command": "execute_command",
    "cmd": "execute_command",
    "shell": "execute_command",
    "terminal": "execute_command",
    # execute_action 别名
    "execute-action": "execute_action",
    "executeaction": "execute_action",
    "action": "execute_action",
    "gui_action": "execute_action",
    "click": "execute_action",
    # screenshot 别名
    "screen-shot": "screenshot",
    "screenshot_screen": "screenshot",
    "capture_screen": "screenshot",
    "screen_capture": "screenshot",
    # read_file 别名
    "read-file": "read_file",
    "readfile": "read_file",
    "read": "read_file",
    "cat": "read_file",
    "open_file": "read_file",
    # list_directory 别名
    "list-directory": "list_directory",
    "listdirectory": "list_directory",
    "ls": "list_directory",
    "list_dir": "list_directory",
    "dir_list": "list_directory",
    # create_file 别名
    "create-file": "create_file",
    "createfile": "create_file",
    "write_file": "create_file",
    "write": "create_file",
    "new_file": "create_file",
    # edit_file 别名
    "edit-file": "edit_file",
    "editfile": "edit_file",
    "edit": "edit_file",
    "modify_file": "edit_file",
    "replace_text": "edit_file",
    # delete_file 别名
    "delete-file": "delete_file",
    "deletefile": "delete_file",
    "delete": "delete_file",
    "rm": "delete_file",
    "remove_file": "delete_file",
    # parse_document 别名
    "parse-document": "parse_document",
    "parsedocument": "parse_document",
    "parse_doc": "parse_document",
    "parse_pdf": "parse_document",
    "document_parse": "parse_document",
    # openclaw_chat 别名
    "openclaw-chat": "openclaw_chat",
    "openclawchat": "openclaw_chat",
    "openclaw": "openclaw_chat",
    # create_task 别名
    "create-task": "create_task",
    "createtask": "create_task",
    "new_task": "create_task",
    "schedule_task": "create_task",
    "timer": "create_task",
    # list_tasks 别名
    "list-tasks": "list_tasks",
    "listtasks": "list_tasks",
    "tasks": "list_tasks",
    "show_tasks": "list_tasks",
    # cancel_task 别名
    "cancel-task": "cancel_task",
    "canceltask": "cancel_task",
    "cancel": "cancel_task",
    "delete_task": "cancel_task",
    # sub_agent 别名
    "sub-agent": "sub_agent",
    "subagent": "sub_agent",
    "sub_agent_run": "sub_agent",
    "agent": "sub_agent",
    "spawn_agent": "sub_agent",
    "child_agent": "sub_agent",
}


def normalize_tool_name(name: str) -> str:
    """规范化工具名：处理常见别名和大小写/下划线变体。

    解析顺序：
      1. 完全匹配（标准名）
      2. 别名映射（如 web-search → web_search）
      3. 大小写不敏感匹配（如 Web_Search → web_search）
      4. 去除下划线/连字符后匹配（如 websearch → web_search）
      5. 模糊匹配（编辑距离 ≤ 2 的最接近工具名）

    若都无法匹配，返回原 name（让服务器返回"工具不存在"错误）。
    """
    if not name or not isinstance(name, str):
        return name

    name = name.strip()

    # 1. 完全匹配
    standard_names = list_tool_names()
    if name in standard_names:
        return name

    # 2. 别名映射（先按原样查，再按小写查）
    if name in _TOOL_NAME_ALIASES:
        return _TOOL_NAME_ALIASES[name]
    name_lower = name.lower()
    if name_lower in _TOOL_NAME_ALIASES:
        return _TOOL_NAME_ALIASES[name_lower]

    # 3. 大小写不敏感匹配
    for std_name in standard_names:
        if std_name.lower() == name_lower:
            return std_name

    # 4. 去除下划线/连字符后匹配
    normalized = name_lower.replace("-", "").replace("_", "")
    for std_name in standard_names:
        if std_name.lower().replace("-", "").replace("_", "") == normalized:
            return std_name
    # 也匹配别名的去分隔符形式
    for alias, target in _TOOL_NAME_ALIASES.items():
        if alias.replace("-", "").replace("_", "") == normalized:
            return target

    # 5. 模糊匹配（编辑距离 ≤ 2）
    def _edit_distance(a: str, b: str) -> int:
        """简单 Levenshtein 距离"""
        if not a:
            return len(b)
        if not b:
            return len(a)
        m, n = len(a), len(b)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        for i in range(m + 1):
            dp[i][0] = i
        for j in range(n + 1):
            dp[0][j] = j
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                cost = 0 if a[i - 1] == b[j - 1] else 1
                dp[i][j] = min(
                    dp[i - 1][j] + 1,
                    dp[i][j - 1] + 1,
                    dp[i - 1][j - 1] + cost,
                )
        return dp[m][n]

    best_match = None
    best_distance = 3  # 只接受距离 ≤ 2
    for std_name in standard_names:
        dist = _edit_distance(name_lower, std_name.lower())
        if dist < best_distance:
            best_distance = dist
            best_match = std_name
    if best_match:
        logger.info(f"[mcp_proxy] 工具名近似匹配: {name!r} → {best_match!r}")
        return best_match

    # 无法匹配，返回原 name
    logger.warning(f"[mcp_proxy] 工具名无法近似匹配: {name!r}")
    return name


# ============================================
# 请求模型
# ============================================
class McpCallRequest(BaseModel):
    """工具调用请求"""
    device_id: Optional[str] = None  # 目标设备 ID（可选，默认调用第一个连接的设备）
    args: dict = {}                  # 工具参数
    timeout: Optional[int] = None    # 超时秒数（可选）


# ============================================
# WebSocket 端点
# ============================================
@router.websocket("/ws/mcp")
async def mcp_websocket_endpoint(websocket: WebSocket):
    """客户端 WebSocket 连接端点

    连接 URL: /ws/mcp?api_key=<key>&device_id=<device_id>
    - api_key: 必填，API Key（由 APIKeyMiddleware 验证）
    - device_id: 必填，设备 ID

    协议：
    - 服务器 → 客户端: mcp_call 消息
    - 客户端 → 服务器: mcp_result / heartbeat 消息
    """
    # WebSocket 端点自行验证 API Key（避免 BaseHTTPMiddleware 兼容性问题）
    api_key = websocket.query_params.get("api_key", "")
    if api_key != cfg.API_KEY:
        logger.warning("[ws] 连接拒绝：API Key 无效")
        await websocket.close(code=1008, reason="API Key 无效")
        return

    # 验证 device_id
    device_id = websocket.query_params.get("device_id")
    if not device_id:
        logger.warning("[ws] 连接拒绝：缺少 device_id 参数")
        await websocket.close(code=1008, reason="缺少 device_id 参数")
        return

    # 接受连接
    await websocket.accept()
    logger.info(f"[ws] 客户端连接: device_id={device_id}")

    manager = get_connection_manager()
    await manager.register(device_id, websocket)

    try:
        while True:
            # 接收客户端消息
            try:
                data = await websocket.receive_json()
            except ValueError:
                logger.warning(f"[ws] 收到非 JSON 消息: device_id={device_id}")
                continue

            msg_type = data.get("type")
            if msg_type == "mcp_result":
                # 工具调用结果
                call_id = data.get("call_id", "")
                result = data.get("result", {})
                logger.info(f"[ws] 收到 mcp_result: device_id={device_id}, "
                            f"call_id={str(call_id)[:8]}")
                ok = await manager.resolve_call(call_id, result)
                if not ok:
                    logger.warning(f"[ws] 未匹配的 call_id: {str(call_id)[:8]}")

            elif msg_type == "heartbeat":
                # 心跳
                ts = data.get("timestamp", 0)
                logger.debug(f"[ws] 心跳: device_id={device_id}, ts={ts}")
                # 回复心跳 ACK
                try:
                    await websocket.send_json({
                        "type": "heartbeat_ack",
                        "timestamp": int(time.time()),
                    })
                except Exception as e:
                    logger.warning(f"[ws] 心跳 ACK 发送失败: {e}")

            elif msg_type == "register_tools":
                # 客户端注册可用工具（可选）
                tools = data.get("tools", [])
                logger.info(f"[ws] 客户端注册工具: device_id={device_id}, tools={tools}")

            else:
                logger.warning(f"[ws] 未知消息类型: {msg_type}, device_id={device_id}")

    except WebSocketDisconnect:
        logger.info(f"[ws] 客户端断开: device_id={device_id}")
    except Exception as e:
        logger.error(f"[ws] 异常: device_id={device_id}, {type(e).__name__}: {e}")
    finally:
        await manager.unregister(device_id)
        try:
            await websocket.close()
        except Exception:
            pass


# ============================================
# HTTP 端点
# ============================================
@router.get("/mcp/tools")
async def list_tools(request: Request):
    """列出可用工具

    返回 MCP_TOOL_SCHEMAS 中定义的所有工具，以及当前已连接的客户端设备列表。
    """
    manager = get_connection_manager()
    devices = manager.get_connected_devices()
    logger.info(f"[tools] 列出工具: {len(MCP_TOOL_SCHEMAS)} 个, 已连接设备: {len(devices)}")
    return {
        "tools": MCP_TOOL_SCHEMAS,
        "tool_names": list_tool_names(),
        "connected_devices": list(devices),
        "device_count": len(devices),
    }


@router.post("/mcp/call/{tool_name}")
async def call_tool(tool_name: str, req: McpCallRequest, request: Request):
    """同步调用工具（用于测试）

    通过 WebSocket 向指定客户端发起工具调用，等待结果返回。
    如不指定 device_id，则使用第一个连接的设备。
    """
    # 工具名近似匹配容错
    original_name = tool_name
    tool_name = normalize_tool_name(tool_name)
    if tool_name != original_name:
        logger.info(f"[call] 工具名规范化: {original_name!r} → {tool_name!r}")

    logger.info(f"[call] 工具调用: tool={tool_name}, device_id={req.device_id}")

    # 验证工具名
    if get_tool_schema(tool_name) is None:
        logger.warning(f"[call] 未知工具: {tool_name}")
        raise HTTPException(status_code=404, detail=f"未知工具: {tool_name}")

    manager = get_connection_manager()

    # 确定 device_id
    device_id = req.device_id
    if not device_id:
        devices = manager.get_connected_devices()
        if not devices:
            logger.warning("[call] 无已连接设备")
            raise HTTPException(status_code=503, detail="无已连接的客户端设备")
        device_id = next(iter(devices))
        logger.info(f"[call] 未指定 device_id，使用第一个: {device_id}")

    # 调用工具
    result = await manager.call_tool(
        device_id=device_id,
        tool_name=tool_name,
        args=req.args,
        timeout=req.timeout,
    )

    return {
        "tool": tool_name,
        "device_id": device_id,
        "result": result,
    }
