# Crowl 桌面宠物 AI — 开源核心版

> **说明**：本仓库为 Crowl 桌面宠物（名字由来："crow"+"owl"） AI 项目的**开源核心部分**，仅包含客户端 Electron 前端与 Python 后端的核心实现，不包含私有模型权重、商业资源、身份提示词（`IDENTITY.md`）及个人配置。

---

## 目录

- [项目简介](#项目简介)
- [开源范围](#开源范围)
- [核心特性](#核心特性)
- [目录结构](#目录结构)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
  - [客户端（Windows）](#客户端windows)
  - [服务端（Linux）](#服务端linux)
- [配置说明](#配置说明)
- [第三方开源项目鸣谢](#第三方开源项目鸣谢)
- [许可证](#许可证)

---

## 项目简介

**Crowl** 是一款面向 Windows 桌面的智能宠物 AI 助手。它以一个常驻桌面的 3D 角色为核心，提供自然语言对话、工具调用、长期记忆、语音唤醒、任务编排、联网搜索、Claude Code 集成等能力。

项目采用**客户端-服务端分离架构**：

- **客户端（`legacy/`）**：基于 Electron + Three.js 的透明桌面宠物窗口、聊天窗口、扩展软件面板等。
- **服务端（`server/`）**：基于 FastAPI + Python 的统一后端，负责 LLM 代理、记忆系统、任务调度、MCP 工具、OSINT 情报等重计算任务。

---

## 开源范围

本仓库仅开源以下核心模块：

| 模块 | 路径 | 说明 |
|------|------|------|
| Electron 客户端 | `legacy/` | 桌面宠物渲染、系统托盘、窗口管理、前端 UI、云盘页面（`cloud_drive.html/js`） |
| Python 统一后端 | `server/backend/` | FastAPI 服务、LLM 客户端、记忆、搜索、任务调度、MCP 工具代理、SENTINEL 子系统、测试 |
| 服务端部署与运维脚本 | `server/` 顶层 | vLLM/LM Studio 启动、模型加载调试、GGUF 补丁、健康检查、SearXNG 配置等脚本 |
| 一键部署脚本 | `server/deploy/` | Linux 远程部署、SearXNG 安装、DocParser 上传、OpenClaw Gateway 服务 |
| 网络通道 | `server/net_channel/` | 反向隧道 / 穿透通道脚本 |
| SENTINEL 部署与 OSINT | `server/sentinel_deploy/`、`server/sentinel_osint/` | 情报子系统部署编排、OSINT 工具链 |
| 架构与部署文档 | `legacy/ARCHITECTURE.md`、`legacy/docs/` | 系统架构、部署指南、改造计划 |
| 技能提示词模板 | `legacy/skill/`、`server/backend/data/prompts/skill/` | 工具调用与任务技能说明（开源版已脱敏） |

**未开源内容（本仓库中已移除或替换）**：

- `legacy/IDENTITY.md` 已替换为空白文件（涉及角色人设与私有提示词）。
- 所有真实密码、API Token、IP 地址已脱敏为 `password` / `XXX.XX.XX.XX`。
- 原始角色模型文件（`.bbmodel` / UE5 资源）已替换为空白文件。
- 大型二进制工具（`music-dl.exe`、`yt-dlp.exe`）与缓存数据（`legacy/data/`）未包含在本仓库中。
- 个人桌面路径、私有账号信息已移除或泛化。

---

## 核心特性

- **自然语言对话**：基于兼容 OpenAI API 的本地/远程大模型（默认 Qwen3.6），支持流式输出与思考过程展示。
- **MCP 工具系统**：支持桌面操作、文件管理、浏览器操作、联网搜索、任务编排、Claude Code、音乐控制等工具。
- **长期记忆**：基于 ChromaDB + BAAI/bge-m3（1024 维）向量存储，支持语义/情景/摘要三类记忆。
- **任务调度与编排**：支持未来指定时间的定时任务，任务结果以普通聊天消息回显。
- **语音交互**：本地 Vosk 唤醒词检测 + VAD 命令录音 + faster-whisper / ChatTTS 语音合成。
- **桌面宠物渲染**：默认 Electron + Three.js（Blockbench 模型），可选 UE5.8 高保真渲染。
- **安全与容错**：熔断器、降级管理、指数退避重试、原子文件写入、3 文件日志轮转。
- **扩展软件面板**：内置 7 类工具卡片，支持聊天内嵌与独立窗口两种打开方式。

---

## 目录结构

```
github/
├── legacy/                      # Electron 客户端
│   ├── main.js                  # 主进程：窗口、托盘、IPC、UE5 子进程管理
│   ├── renderer.js              # 宠物渲染（Three.js）
│   ├── chat.html / chat.js      # 聊天窗口
│   ├── extensions.html          # 扩展软件面板
│   ├── cloud_drive.html / js    # 云盘页面
│   ├── frontend/                # 共享 UI 组件、样式、音效、字体缩放
│   ├── launcher/                # C++ 启动器源码
│   ├── new_studio/              # 内置扩展工具页面
│   ├── skill/                   # 客户端技能提示词
│   ├── tools/                   # 客户端工具（音频/视频下载器配置）
│   ├── docs/                    # 部署与架构文档
│   └── ARCHITECTURE.md          # 完整系统架构文档
│
├── server/
│   ├── *.py / *.sh              # 服务端运维脚本（vLLM 启动、GGUF 补丁、健康检查等）
│   ├── deploy.py                # 一键部署入口（已脱敏路径）
│   ├── deploy/                  # Linux 远程部署与 SearXNG 安装脚本
│   ├── net_channel/             # 网络通道 / 反向隧道脚本
│   ├── sentinel_deploy/         # SENTINEL 情报子系统部署编排
│   ├── sentinel_osint/          # OSINT 工具链
│   └── backend/                 # Python 统一后端
│       ├── main.py              # FastAPI 入口
│       ├── config.py            # 服务端配置（已脱敏）
│       ├── auth/                # API Key 认证
│       ├── chat/                # 聊天历史与路由
│       ├── llm/                 # LLM 客户端与流式解析
│       ├── memory/              # 长期记忆系统
│       ├── mcp_proxy/           # MCP 工具代理与 WebSocket 管理
│       ├── search/              # 联网搜索与深度搜索
│       ├── tasks/               # 任务调度与编排
│       ├── safety/              # 熔断、降级、重试、日志
│       ├── sentinel/            # SENTINEL-OSINT 情报子系统
│       ├── sub_agent/           # 子代理测试与调试脚本
│       ├── tests/               # 后端单元与集成测试
│       └── data/prompts/        # 服务端系统提示词与技能
│
└── README.md                    # 本文件
```

---

## 技术栈

### 客户端

- [Electron](https://www.electronjs.org/) — 跨平台桌面应用框架
- [Node.js](https://nodejs.org/)
- [Three.js](https://threejs.org/) — 3D 角色渲染
- [Marked](https://marked.js.org/) — Markdown 渲染
- [KaTeX](https://katex.org/) — 数学公式渲染

### 服务端

- [Python 3.10+](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/) — Web 框架
- [Pydantic](https://docs.pydantic.dev/) — 数据校验
- [OpenAI Python SDK](https://github.com/openai/openai-python) — LLM API 调用
- [LangGraph](https://langchain-ai.github.io/langgraph/) / [LangChain](https://python.langchain.com/) — 任务编排
- [ChromaDB](https://www.trychroma.com/) — 向量数据库
- [Sentence-Transformers](https://www.sbert.net/) + [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) — 文本嵌入
- [PostgreSQL](https://www.postgresql.org/) + [psycopg2](https://www.psycopg.org/) / [asyncpg](https://github.com/MagicStack/asyncpg) — 关系数据库
- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper) — 语音转文字
- [ChatTTS](https://github.com/2noise/ChatTTS) — 文字转语音
- [PyTorch](https://pytorch.org/) / [TorchAudio](https://pytorch.org/audio/)
- [Vosk](https://alphacephei.com/vosk/) — 本地唤醒词识别
- [WebRTC VAD](https://github.com/wiseman/py-webrtcvad) — 语音活动检测
- [SearXNG](https://docs.searxng.org/) — 元搜索引擎
- [docling](https://github.com/DS4SD/docling) / [MinerU](https://github.com/opendatalab/MinerU) / [python-docx](https://python-docx.readthedocs.io/) / [pypdfium2](https://pypdfium2.readthedocs.io/) / [pdfplumber](https://github.com/jsvine/pdfplumber) / [openpyxl](https://openpyxl.readthedocs.io/) / [python-pptx](https://python-pptx.readthedocs.io/) — 文档解析

### 可选/外部服务

- [LM Studio](https://lmstudio.ai/) / [llama.cpp](https://github.com/ggerganov/llama.cpp) — 本地 LLM 推理
- [vLLM](https://github.com/vllm-project/vllm) — 服务端 LLM 推理
- [CompreFace](https://github.com/exadel-inc/CompreFace) — 人脸识别（SENTINEL 模块）
- [Neo4j](https://neo4j.com/) — 图谱数据库
- [Milvus](https://milvus.io/) / [Qdrant](https://qdrant.tech/) — 向量检索
- [Redis](https://redis.io/) + [Celery](https://docs.celeryq.dev/) — 缓存与任务队列

---

## 快速开始

### 客户端（Windows）

1. 进入客户端目录：

```powershell
cd legacy
```

2. 安装 Node.js 依赖：

```powershell
npm install
```

3. 启动客户端（开发模式）：

```powershell
npm start
```

> 完整体验需要配合服务端运行，并配置 `legacy/settings.html` 中的后端地址与 API Key。

### 服务端（Linux）

1. 进入后端目录：

```bash
cd server/backend
```

2. 创建虚拟环境并安装依赖：

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

3. 配置 PostgreSQL 数据库（详见 `legacy/docs/部署指南.md`）：

```bash
sudo -u postgres psql <<EOF
CREATE USER petuser WITH PASSWORD 'password';
CREATE DATABASE petfox OWNER petuser;
GRANT ALL PRIVILEGES ON DATABASE petfox TO petuser;
EOF

psql -U petuser -d petfox -f storage/schema.sql
```

4. 启动服务：

```bash
python main.py
```

服务端默认监听 `0.0.0.0:9000`，提供 OpenAI 兼容的 `/v1/chat/completions` 等端点。

---

## 配置说明

服务端核心配置位于 `server/backend/config.py`，主要字段说明：

| 字段 | 默认值 | 说明 |
|------|--------|------|
| `API_KEY` | `password` | 服务端 API 认证密钥，**生产环境请务必修改** |
| `HOST` | `XXX.XX.XX.XX` | 服务端对外地址占位符 |
| `BACKEND_PORT` | `9000` | 统一后端端口 |
| `LMSTUDIO_PORT` | `1234` | LM Studio 本地端口 |
| `DATABASE_URL` | `postgresql://petuser:password@localhost:5432/petfox` | PostgreSQL 连接串 |
| `SEARXNG_URL` | `http://XXX.XX.XX.XX:8888` | SearXNG 服务地址 |
| `MCP_WS_SECRET` | `password` | MCP WebSocket HMAC 密钥 |
| `OPENCLAW_GATEWAY_TOKEN` | `password` | OpenClaw Gateway 认证 Token |

> 所有默认值中的 `password` / `XXX.XX.XX.XX` 均为占位符，部署前请替换为实际值。

---

## 第三方开源项目鸣谢

Crowl 的诞生离不开以下优秀的开源项目与社区（排名不分先后）：

- [Electron](https://www.electronjs.org/)
- [Node.js](https://nodejs.org/)
- [Three.js](https://threejs.org/)
- [Python](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Uvicorn](https://www.uvicorn.org/)
- [Pydantic](https://docs.pydantic.dev/)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [LangGraph](https://langchain-ai.github.io/langgraph/)
- [LangChain](https://python.langchain.com/)
- [ChromaDB](https://www.trychroma.com/)
- [Sentence-Transformers](https://www.sbert.net/)
- [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3)
- [PostgreSQL](https://www.postgresql.org/)
- [psycopg2](https://www.psycopg.org/)
- [asyncpg](https://github.com/MagicStack/asyncpg)
- [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper)
- [ChatTTS](https://github.com/2noise/ChatTTS)
- [PyTorch](https://pytorch.org/)
- [Vosk](https://alphacephei.com/vosk/)
- [WebRTC VAD](https://github.com/wiseman/py-webrtcvad)
- [SearXNG](https://docs.searxng.org/)
- [docling](https://github.com/DS4SD/docling)
- [MinerU](https://github.com/opendatalab/MinerU)
- [python-docx](https://python-docx.readthedocs.io/)
- [pypdfium2](https://pypdfium2.readthedocs.io/)
- [pdfplumber](https://github.com/jsvine/pdfplumber)
- [openpyxl](https://openpyxl.readthedocs.io/)
- [python-pptx](https://python-pptx.readthedocs.io/)
- [LM Studio](https://lmstudio.ai/)
- [llama.cpp](https://github.com/ggerganov/llama.cpp)
- [vLLM](https://github.com/vllm-project/vllm)
- [Marked](https://marked.js.org/)
- [KaTeX](https://katex.org/)
- [CompreFace](https://github.com/exadel-inc/CompreFace)
- [Neo4j](https://neo4j.com/)
- [Milvus](https://milvus.io/)
- [Qdrant](https://qdrant.tech/)
- [Redis](https://redis.io/)
- [Celery](https://docs.celeryq.dev/)

---

## 许可证

本开源核心版采用 [GNU General Public License v3.0](LICENSE)（GPL-3.0）。

> 注意：本仓库不包含原始项目中的私有模型、商业美术资源、角色人设提示词及个人配置。第三方依赖请遵循各自的开源许可证。
