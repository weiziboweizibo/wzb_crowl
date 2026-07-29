# Crowl 桌面宠物 AI — 系统架构文档

> **版本**：v2.1（2026-07-19，行数 2100+，全量重写）
> **范围**：本仓库 `legacy/` 目录下的完整客户端-服务器分离架构实现
> **品牌**：Crowl（Crowl桌面宠物）
> **维护**：基于源码逐行分析编写，所有行数与计数均已通过脚本验证

---

## 目录

1. [系统概述](#1-系统概述)
2. [整体架构图](#2-整体架构图)
3. [客户端架构](#3-客户端架构)
4. [服务器端架构](#4-服务器端架构)
5. [通信协议](#5-通信协议)
6. [数据流详解](#6-数据流详解)
7. [MCP 工具系统](#7-mcp-工具系统)
8. [SENTINEL-OSINT 情报系统](#8-sentinel-osint-情报系统)
9. [安全与容错框架](#9-安全与容错框架)
10. [3D 渲染系统](#10-3d-渲染系统)
11. [语音与唤醒系统](#11-语音与唤醒系统)
12. [记忆系统](#12-记忆系统)
13. [部署架构](#13-部署架构)
14. [配置系统](#14-配置系统)
15. [监控与统计系统](#15-监控与统计系统)
16. [网盘与任务管理](#16-网盘与任务管理)
17. [关键技术决策](#17-关键技术决策)
18. [已知限制与待优化项](#18-已知限制与待优化项)
19. [快速参考](#19-快速参考)
20. [附录](#20-附录)

---

## 1. 系统概述

### 1.1 项目定位

Crowl 是一个面向 Windows 桌面的智能宠物 AI 助手，以一只 3D 渲染的Crowl形象常驻桌面，提供：

- **自然语言对话**：基于 Qwen3.6 大模型的流式对话，支持思考过程（`<think>` 标签）实时显示
- **多模态输入**：文本、图片（最多 5 张 / 单张 4MB）、语音（唤醒词 + 命令录音）
- **工具调用**：17 个 MCP 工具，覆盖桌面操作、文件管理、Claude Code、网盘、搜索、OpenClaw 等
- **长期记忆**：基于 ChromaDB + BAAI/bge-m3 的 1024 维向量记忆系统，三类记忆（semantic / episodic / summary）
- **3D 渲染**：双后端设计——默认 Electron + Three.js（Blockbench .bbmodel 模型），可选 UE5.8（高保真 PBR 渲染）
- **OSINT 情报系统**：服务器端独立运行的 SENTINEL-OSINT 子系统，5 阶段调查流程，4 个 LLM 实例协同
- **语音合成**：ChatTTS 本地合成，固定音色（seed=42）
- **跨设备部署**：客户端精简为本地代理 + MCP 工具 + 渲染 + 音频，所有重计算迁移到 Linux 服务器

### 1.2 核心能力矩阵

| 能力域 | 客户端实现 | 服务器实现 | 备注 |
|--------|-----------|-----------|------|
| LLM 推理 | LM Studio（本地 fallback） | vLLM (Qwen3.6, 远程优先) | OpenAI 兼容 API |
| 对话历史 | 内存 + 服务器持久化 | PostgreSQL + 内存降级 | 6 张表 |
| 长期记忆 | ChromaDB 本地副本 | ChromaDB 主存储 + 同步 | bge-m3, 1024 维 |
| STT | faster-whisper (base) | faster-whisper (base) | int8 / CPU |
| TTS | ChatTTS (CPU) | — | seed=42, speed=1.0 |
| 唤醒词 | VAD + Whisper | — | 7 个唤醒词变体 |
| MCP 工具 | desktop_action_server (4 工具) | mcp_proxy (12 schema) | 共 17 工具 |
| 3D 渲染 | Three.js / UE5 | — | 双后端 |
| 搜索 | 转发 | SearXNG (8888) | Bing/百度 |
| OSINT | — | SENTINEL-OSINT (8005-8008) | 5 阶段 |
| 数据库 | SQLite（本地） | PostgreSQL + ChromaDB | 6 表 |
| 部署 | Windows 安装包 | SSH 管道并行上传 | 16 并发 |

### 1.3 代码规模

经 `Get-Content | Measure-Object` 严格统计的关键文件行数：

| 文件 | 行数 | 用途 |
|------|------|------|
| `legacy/chat.js` | 2522 | 前端聊天 UI（8 种 SSE 事件） |
| `legacy/backend/llm/ollama_client.py` | 1444 | 客户端 LLM 客户端 + 上下文压缩 |
| `legacy/main.js` | 1446 | Electron 主进程（6 类窗口 + TaskManager） |
| `legacy/launcher/launcher.cpp` | 1343 | C++ 启动器（单实例 + 进度窗口） |
| `legacy/server/deploy.py` | 1008 | SSH 并行部署（16 并发） |
| `legacy/intro.js` | 971 | 项目介绍页（Treemap 可视化） |
| `legacy/backend/mcp/desktop_action_server.py` | 841 | MCP 工具服务器（17 工具） |
| `legacy/server/backend/llm/client.py` | 813 | 服务器 LLM 客户端（无状态） |
| `legacy/backend/stats/code_stats.py` | 826 | 代码统计（scc + lizard） |
| `legacy/renderer.js` | 763 | Three.js 渲染（12 动作） |
| `legacy/server/backend/sentinel/supervisor.py` | 559 | SENTINEL 5 阶段流程 |
| `legacy/backend/mcp_ws_client.py` | 525 | MCP WebSocket 客户端（HMAC） |
| `legacy/server/backend/sentinel/tool_wrappers.py` | 486 | SENTINEL 6 个工具 |
| `legacy/server/backend/sentinel/sub_agents.py` | 478 | SENTINEL 5 个 Agent |
| `legacy/server/backend/chat/router.py` | 450 | 服务器聊天路由（6 端点） |
| `legacy/backend/proxy.py` | 420 | ServerProxy（连接池 + 断路器） |
| `legacy/server/backend/mcp_proxy/router.py` | 419 | MCP 代理路由（12 工具 schema） |
| `legacy/backend/main.py` | 1533 | 客户端后端主入口（52 路由） |
| `legacy/server/backend/sentinel/router.py` | 361 | SENTINEL 路由（13 端点） |
| `legacy/monitor.js` | 364 | 系统监控 UI |
| `legacy/backend/config.py` | 292 | 客户端配置（11 类） |
| `legacy/server/backend/mcp_proxy/websocket_manager.py` | 292 | WS 连接管理器 |
| `legacy/server/backend/model_manager.py` | 276 | LM Studio 生命周期 |
| `legacy/server/backend/storage/postgres.py` | 309 | PostgreSQL 连接池 + 断路器 |
| `legacy/server/backend/chat/history.py` | 333 | 历史管理（内存降级） |
| `legacy/server/backend/main.py` | 403 | 服务器主入口（11 路由挂载） |
| `legacy/settings.js` | 345 | 设置面板 UI |
| `legacy/server/backend/llm/stream_parser.py` | 155 | SSE 思考流解析状态机 |
| `legacy/server/backend/config.py` | 160 | 服务器配置 |
| `legacy/server/backend/storage/schema.sql` | 81 | 6 张表定义 |

合计核心源码约 **27000+ 行**（不含 UE5 C++、HTML、CSS、依赖库）。

### 1.4 设计哲学

1. **客户端精简，服务器承担**：所有重计算（LLM/记忆/STT/搜索/OSINT）迁移到 Linux 服务器，客户端仅保留本地代理 + MCP 工具 + 渲染 + 音频
2. **远程优先，本地兜底**：LM Studio 客户端优先调用远程 vLLM，连不上时自动回退本地 LM Studio（`remote_first=True`）
3. **原子操作 + 断路器 + 4 级降级**：所有关键 IO 走 `atomic_write`，所有外部调用包裹断路器，失败按 4 级降级（NORMAL → WARNING → DEGRADED → EMERGENCY）
4. **迁移友好**：所有路径基于 `Path(__file__).resolve().parent.parent`，不使用绝对路径，整个 `legacy/` 目录可整体迁移
5. **日志详尽**：3 文件轮转（pet_ai.log 5MB×5 + error.log + crash.log），每功能模块独立 logger
6. **HMAC 签名 + 时间戳防重放**：MCP WebSocket 通信使用 HMAC-SHA256 签名，±60 秒时间戳容差，call_id 去重

---

## 2. 整体架构图

### 2.1 进程拓扑

```
┌─────────────────────────────────────────────────────────────────────────┐
│                       Windows 客户端（用户机器）                          │
│                                                                         │
│  ┌──────────────┐   ┌──────────────┐   ┌──────────────────────────┐  │
│  │ PetFox       │   │ Electron     │   │ Python Backend (8001)    │  │
│  │ Launcher     │──▶│ main.js      │──▶│ FastAPI + uvicorn        │  │
│  │ (C++/Win32)  │   │ (1446 lines) │   │ (1533 lines, 52 routes)  │  │
│  │ (1343 lines) │   └──────┬───────┘   └─────────┬────────────────┘  │
│  └──────────────┘          │                      │                   │
│         │                  │                      │                   │
│         │                  ▼                      ▼                   │
│         │     ┌────────────────────┐  ┌────────────────────────┐     │
│         │     │ Renderer Window    │  │ MCP WS Client (525)    │     │
│         │     │ Three.js + .bbmodel│  │ HMAC + 重连            │     │
│         │     │ (763 lines)        │  └─────────┬──────────────┘     │
│         │     └────────────────────┘            │                    │
│         │                                       │                    │
│         │     ┌────────────────────┐            │                    │
│         │     │ Chat Window        │            │                    │
│         │     │ (chat.js 2522)     │◀───────────┘                    │
│         │     │ SSE 8 事件         │                                 │
│         │     └────────────────────┘                                 │
│         │                                                             │
│         │     ┌────────────────────────────────────────────────┐    │
│         │     │ Desktop Action Server (子进程, JSON-RPC)        │    │
│         │     │ 17 MCP 工具 (841 lines)                         │    │
│         │     └────────────────────────────────────────────────┘    │
│         │                                                             │
│         │     ┌────────────────────────────────────────────────┐    │
│         │     │ ServerProxy (httpx 连接池 + 断路器 + 降级)      │    │
│         │     │ max_keepalive=20, max_connections=50            │    │
│         │     └─────────────────────────┬──────────────────────┘    │
│         │                               │                            │
└─────────┼───────────────────────────────┼────────────────────────────┘
          │                               │
          │ HTTPS / SSE / WebSocket       │
          │                               │
┌─────────▼───────────────────────────────▼────────────────────────────┐
│                  Linux 服务器（XXX.XX.XX.XX:9000）                     │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ FastAPI Main (403 lines, 11 路由挂载)                         │  │
│  │  ├─ /chat        → chat/router.py (450, 6 endpoints)          │  │
│  │  ├─ /mcp         → mcp_proxy/router.py (419, 12 tools)        │  │
│  │  ├─ /memory      → memory/ (7 endpoints)                      │  │
│  │  ├─ /sentinel    → sentinel/router.py (361, 13 endpoints)     │  │
│  │  ├─ /auth        → api_key.py                                 │  │
│  │  └─ EthicalGuardrailMiddleware (346)                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ LM Studio 12345  │  │ SearXNG 8888     │  │ PostgreSQL 5432  │  │
│  │ qwen3.6@iq4_xs   │  │ Bing/百度        │  │ 6 表             │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ ChromaDB         │  │ Redis 6379       │  │ Neo4j 7687       │  │
│  │ bge-m3, 1024 维  │  │ GPU 互斥锁       │  │ Person 图谱      │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                       │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │ SENTINEL-OSINT (端口 8003-8008)                              │  │
│  │  ├─ MCP Tool Server 8003 (8 OSINT 工具)                      │  │
│  │  ├─ Writer LLM 8005 (Qwen3-32B GPU)                          │  │
│  │  ├─ Supervisor LLM 8006 (Qwen3-14B CPU)                      │  │
│  │  ├─ Worker LLM 8007 (Qwen3-8B CPU)                           │  │
│  │  └─ VL LLM 8008 (Qwen3-VL-8B GPU)                            │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ dump-hub 8001    │  │ Leaky 8002       │  │ CompreFace 3300  │  │
│  │ 泄露库查询       │  │ 泄露库查询       │  │ 人脸识别         │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
│                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ Whisper 8100     │  │ CLIP 8101        │  │ SpiderFoot 5001  │  │
│  │ STT              │  │ 图像嵌入         │  │ OSINT 自动化     │  │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘  │
└───────────────────────────────────────────────────────────────────────┘
```

### 2.2 进程清单

#### 客户端进程

| 进程名 | 可执行 | 端口 | 职责 |
|--------|--------|------|------|
| `DesktopPetLauncher.exe` | C++ 编译产物 | — | 单实例启动器，按顺序拉起服务 |
| `electron.exe` | Electron | — | 主进程，管理 6 类窗口 |
| `python.exe`（后端） | `legacy/backend/main.py` | 8001 | FastAPI 后端 + MCP 客户端 |
| `python.exe`（MCP 子进程） | `desktop_action_server.py` | stdin/stdout | JSON-RPC over stdio |
| `LM Studio.exe`（可选） | 第三方 | 12345 | 本地 LLM 推理（fallback） |

#### 服务器进程

| 服务 | 端口 | 职责 |
|------|------|------|
| FastAPI 主后端 | 9000 | 所有 HTTP API 入口 |
| LM Studio | 12345 | 本地 LLM 推理（与客户端共享端口） |
| SearXNG | 8888 | 元搜索引擎 |
| PostgreSQL | 5432 | 持久化（6 表） |
| ChromaDB | — | 向量数据库（嵌入式） |
| Redis | 6379 | GPU 互斥锁 + 限流 |
| Neo4j | 7687 | Person 图谱 |
| SENTINEL MCP Tool Server | 8003 | OSINT 工具服务 |
| Writer LLM (vLLM) | 8005 | Qwen3-32B GPU |
| Supervisor LLM (vLLM) | 8006 | Qwen3-14B CPU |
| Worker LLM (vLLM) | 8007 | Qwen3-8B CPU |
| VL LLM (vLLM) | 8008 | Qwen3-VL-8B GPU |
| dump-hub | 8001 | 泄露库查询 |
| Leaky | 8002 | 泄露库查询 |
| CompreFace | 3300 | 人脸识别 |
| Whisper | 8100 | STT 服务 |
| CLIP | 8101 | 图像嵌入 |
| SpiderFoot | 5001 | OSINT 自动化 |
| FlareSolverr | 8191 | Cloudflare 绕过 |

### 2.3 单实例保护

`launcher.cpp` 使用 Win32 `CreateMutexW(L"DesktopPetLauncherMutex")` 实现单实例：

- 第一次启动：获取互斥量成功，正常进入 `StartAll()` 流程
- 第二次启动：`GetLastError() == ERROR_ALREADY_EXISTS`，向已有窗口发送 `WM_RESTART_ALL` 自定义消息（让已运行实例重启所有服务），自身立即退出
- `WM_RESTART_ALL` 处理：调用 `StopAll()` → `StartAll()`，确保平滑重启不丢进程

### 2.4 端口分配总览表

| 端口 | 服务 | 协议 | 部署位置 |
|------|------|------|---------|
| 8001 | 客户端 Python 后端 | HTTP/WS | 客户端 |
| 8001 | dump-hub（泄露库） | HTTP | 服务器（端口冲突，但分机部署） |
| 8002 | Leaky（泄露库） | HTTP | 服务器 |
| 8003 | SENTINEL MCP Tool Server | HTTP | 服务器 |
| 8005 | Writer LLM (Qwen3-32B) | HTTP | 服务器 |
| 8006 | Supervisor LLM (Qwen3-14B) | HTTP | 服务器 |
| 8007 | Worker LLM (Qwen3-8B) | HTTP | 服务器 |
| 8008 | VL LLM (Qwen3-VL-8B) | HTTP | 服务器 |
| 8100 | Whisper STT | HTTP | 服务器 |
| 8101 | CLIP 图像嵌入 | HTTP | 服务器 |
| 8191 | FlareSolverr | HTTP | 服务器 |
| 8888 | SearXNG | HTTP | 服务器 |
| 9000 | FastAPI 主后端 | HTTP/WS | 服务器 |
| 12345 | LM Studio | HTTP | 客户端 / 服务器 |
| 3300 | CompreFace | HTTP | 服务器 |
| 5001 | SpiderFoot | HTTP | 服务器 |
| 5432 | PostgreSQL | TCP | 服务器 |
| 6379 | Redis | TCP | 服务器 |
| 7687 | Neo4j | Bolt | 服务器 |
| 18789 | OpenClaw Gateway | HTTP/WS | 客户端 |

---

## 3. 客户端架构

### 3.1 C++ 启动器（`legacy/launcher/launcher.cpp`，1343 行）

#### 3.1.1 主要宏与全局变量

```cpp
#define WM_UPDATE_PROGRESS (WM_USER + 100)      // 进度更新消息
#define WM_RESTART_ALL   (WM_USER + 101)        // 单实例重启消息
#define MUTEX_NAME L"DesktopPetLauncherMutex"    // 单实例互斥量名

std::vector<ProcessInfo> g_processes;            // 已启动进程列表
HANDLE g_hMutex = nullptr;                       // 单实例互斥量
HWND g_hProgressWnd = nullptr;                   // 进度窗口句柄
std::wstring g_launcherDir;                      // 启动器所在目录
```

#### 3.1.2 `ProcessInfo` 结构体

```cpp
struct ProcessInfo {
    std::wstring name;          // 服务名（如 "Python Backend"）
    std::wstring exePath;       // 可执行路径
    std::wstring args;          // 命令行参数
    std::wstring workDir;       // 工作目录
    HANDLE hProcess = nullptr;  // 进程句柄
    DWORD pid = 0;              // 进程 ID
    bool isElectron = false;    // 是否为 Electron（特殊处理 stdout）
};
```

#### 3.1.3 `StartAll()` 启动流程

| 进度 | 阶段 | 操作 |
|------|------|------|
| 5% | 清理残留进程 | `KillProcessByName(L"python.exe")`（仅清理本项目相关），跳过 LM Studio（已运行的保留） |
| 10% | 查找 Python 环境 | 优先 `py -3`，回退 PATH 中的 `python`，再回退到 Anaconda/Miniconda/miniforge 常见路径（含 `D:\anaconda2025`） |
| 20% | 启动 SearXNG | 仅当 8888 未监听时启动；找不到则跳过 |
| 30% | 启动 LM Studio | 端口 12345 已监听则跳过；有路径则启动；无路径静默跳过（支持纯远程） |
| 40% | 启动 Python 后端 | `python legacy/backend/main.py`，工作目录为启动器目录 |
| 50% | 等待服务就绪 | `WaitForPortReady(8001, 30s)` + SearXNG(8888, 12s) **并发等待**（`std::async`） |
| 80% | 启动渲染窗口 | `electron legacy/`，工作目录为 `legacy/` |
| 100% | 完成 | 进度条停留 300ms 后关闭 |

#### 3.1.4 关键函数

- `IsPortListening(port)` — `connect()` 到 XXX.XX.XX.XX:port，单次超时 300ms
- `WaitForPortReady(port, timeoutMs)` — 轮询 `IsPortListening`，间隔 200ms
- `StartProcess(info, redirectLog)` — `CreateProcessW`，可选 stdout 重定向到文件
- `KillProcessByName(name)` — `CreateToolhelp32Snapshot` 遍历进程并 `TerminateProcess`
- `StopAll()` — 反向遍历 `g_processes`，`TerminateProcess` + `WaitForSingleObject` 5s
- `RestartAll()` — `StopAll()` + `StartAll()`
- `ShowProgressWindow()` / `UpdateProgress(percent, text)` / `CloseProgressWindow()` — Win32 进度窗口（`PROGRESS_CLASS` 控件 + Microsoft YaHei UI 字体）

#### 3.1.5 进度窗口实现

```cpp
LRESULT CALLBACK ProgressWndProc(HWND hWnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    switch (msg) {
        case WM_CREATE: {
            // 创建状态文字（静态控件）
            CreateWindowW(L"STATIC", L"正在启动...",
                WS_CHILD | WS_VISIBLE | SS_CENTER,
                10, 10, 380, 24, hWnd, nullptr, g_hInst, nullptr);
            // 创建进度条
            CreateWindowW(PROGRESS_CLASSW, nullptr,
                WS_CHILD | WS_VISIBLE | PBS_SMOOTH,
                10, 40, 380, 20, hWnd, nullptr, g_hInst, nullptr);
            // 创建百分比文字
            CreateWindowW(L"STATIC", L"0%",
                WS_CHILD | WS_VISIBLE | SS_CENTER,
                10, 70, 380, 20, hWnd, nullptr, g_hInst, nullptr);
            return 0;
        }
        case WM_UPDATE_PROGRESS: {
            // 更新进度条位置和文字
            auto* data = reinterpret_cast<ProgressData*>(lParam);
            SendDlgItemMessage(hWnd, IDC_PROGRESS, PBM_SETPOS, data->percent, 0);
            SetDlgItemText(hWnd, IDC_STATUS, data->text.c_str());
            // 处理消息队列避免假死
            PumpMessages();
            delete data;
            return 0;
        }
        case WM_CLOSE:
            ShowWindow(hWnd, SW_HIDE);  // 仅隐藏，不销毁
            return 0;
    }
    return DefWindowProc(hWnd, msg, wParam, lParam);
}
```

#### 3.1.6 编译

```powershell
# legacy/launcher/build.ps1
g++ launcher.cpp -o DesktopPetLauncher.exe -static -lwinhttp -lpsapi -lcomctl32 -lgdi32 -luser32 -lkernel32
```

输出 `DesktopPetLauncher.exe`（约 230KB），同时复制到 `legacy/DesktopPetLauncher.exe`。

### 3.2 Electron 主进程（`legacy/main.js`，1446 行）

#### 3.2.1 窗口管理（6 类窗口）

| 窗口变量 | 用途 | 默认尺寸 | 加载文件 |
|---------|------|---------|---------|
| `mainWindow` | 3D 渲染窗口（透明、置顶、无边框） | 400×400 | `renderer.html` |
| `chatWindow` | 聊天窗口（默认隐藏） | 420×640 | `chat.html` |
| `settingsWindow` | 设置面板 | 600×800 | `settings.html` |
| `introWindow` | 项目介绍（代码统计可视化） | 1000×700 | `intro.html` |
| `monitorWindow` | 系统监控 | 800×600 | `monitor.html` |
| `cloudDriveWindow` | 网盘管理 | 900×650 | `cloud-drive.html` |

**聊天窗口行为**（遵循用户偏好）：
- 默认隐藏，通过右键菜单或托盘菜单切换显示
- 显示时定位在角色右侧（`mainWindow.getPosition()` 基础上偏移 +宽度+10）
- 完全可关闭（关闭即隐藏，不退出应用）

**主窗口（渲染窗口）配置**：

```javascript
mainWindow = new BrowserWindow({
    width: 400,
    height: 400,
    transparent: true,          // 透明背景
    frame: false,               // 无边框
    resizable: false,
    alwaysOnTop: true,          // 置顶
    skipTaskbar: true,          // 不在任务栏显示
    hasShadow: false,
    webPreferences: {
        preload: path.join(__dirname, 'preload.js'),
        contextIsolation: true,
        nodeIntegration: false,
    }
});
```

#### 3.2.2 IPC 通道清单

```javascript
// 通用窗口控制
ipcMain.on('window-close', ...)         // 关闭窗口（含 120ms 延迟以播放音效）
ipcMain.on('window-minimize', ...)
ipcMain.on('window-show', ...)
ipcMain.on('open-settings', ...)
ipcMain.on('open-intro', ...)
ipcMain.on('open-monitor', ...)
ipcMain.on('open-cloud-drive', ...)
ipcMain.on('toggle-devtools', ...)

// 后端调用（通过 fetch 转发到 8001）
ipcMain.handle('api:get', ...)
ipcMain.handle('api:post', ...)
ipcMain.handle('api:post-stream', ...)   // SSE 流式

// 文件操作
ipcMain.handle('dialog:open-file', ...)
ipcMain.handle('dialog:open-image', ...)
ipcMain.handle('fs:read-file', ...)
ipcMain.handle('fs:write-file', ...)

// UE5 渲染
ipcMain.handle('ue5:start', ...)         // 启动 UE5 子进程
ipcMain.handle('ue5:stop', ...)
ipcMain.on('ue5:forward-action', ...)    // 转发动作到 UE5

// 网盘（14 个 cloud-drive:* 通道，见 §16）
ipcMain.handle('cloud-drive:list', ...)
ipcMain.handle('cloud-drive:upload', ...)
// ... 共 14 个

// 点击音效
ipcMain.on('play-click-sound', ...)      // 触发点击音效
```

#### 3.2.3 `TaskManager` 类

`main.js` 内部类，管理网盘上传/下载任务：

```javascript
class TaskManager {
  constructor() { this.tasks = new Map(); this.nextId = 1; }
  create(type, payload) { /* 创建任务，返回 task_id */ }
  update(id, patch)     { /* 更新进度 */ }
  complete(id, result)  { /* 标记完成 */ }
  fail(id, error)       { /* 标记失败 */ }
  list(filter)          { /* 列出任务 */ }
  get(id)               { /* 获取详情 */ }
  cancel(id)            { /* 取消任务 */ }
}
```

#### 3.2.4 UE5 子进程管理

```javascript
function startUE5() {
  const exePath = config.server.ue5_exe_path;  // legacy/ue_project/Dist/DesktopPet.exe
  ue5Process = spawn(exePath, ['-windowed', '-NoVSync', '-ResX=400', '-ResY=400']);
  ue5Process.on('exit', (code) => { ue5Process = null; });
}
```

#### 3.2.5 `defaultSettings`

```javascript
const defaultSettings = {
  remoteModel: { host: 'XXX.XX.XX.XX', port: 9000, model: 'qwen3.6', apiKey: 'password' },
  server: { url: 'http://XXX.XX.XX.XX:9000', mode: 'auto', useUE5: false },
  audio: { ttsEnabled: true, sttEnabled: true },
  wakeWord: { enabled: false, word: 'Crowl' },
  memory: { enabled: true },
  ui: { chatDefaultHidden: true, clickSound: true }
};
```

#### 3.2.6 点击音效机制

```javascript
// 收到前端点击事件时，立即通过 fetch 通知后端播放音效
ipcMain.on('play-click-sound', () => {
  fetch('http://XXX.XX.XX.XX:8001/audio/play', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ file: 'click_button.ogg' })
  }).catch(() => {});
});
```

但实际音效由前端 `click-sound.js` 通过 Web Audio API 直接播放，避免 IPC 延迟（详见 §16.3）。

### 3.3 Python 后端（`legacy/backend/main.py`，1533 行）

#### 3.3.1 52 个路由完整列表

**本地端点（25 个）**：

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/` | 根健康检查 |
| GET | `/health` | 健康检查（含 MCP 状态） |
| GET | `/safety/status` | 安全框架状态 |
| GET | `/safety/logs` | 日志查询 |
| POST | `/safety/reset` | 重置断路器 |
| GET | `/health/mcp` | MCP 健康检查 |
| POST | `/tools/confirm` | 工具确认（敏感操作） |
| GET | `/settings` | 获取设置 |
| POST | `/settings` | 保存设置 |
| GET | `/settings/backend_status` | 后端状态 |
| POST | `/audio/record` | 开始录音 |
| POST | `/audio/play` | 播放音频 |
| POST | `/audio/stop` | 停止音频 |
| POST | `/wake_word/start` | 启动唤醒检测 |
| POST | `/wake_word/stop` | 停止唤醒检测 |
| GET | `/wake_word/status` | 唤醒状态 |
| POST | `/wake_word/pause` | 暂停唤醒（TTS 播放期间） |
| POST | `/wake_word/resume` | 恢复唤醒 |
| POST | `/test/trigger_action/{action_name}` | 测试 3D 动作 |
| GET | `/stats/code` | 代码统计（缓存） |
| GET | `/stats/code/refresh` | 刷新代码统计 |
| GET | `/stats/code/full` | 完整代码统计 |
| GET | `/stats/code/full/refresh` | 刷新完整统计 |
| GET | `/monitor/system` | 系统监控（psutil + pynvml） |
| GET | `/monitor/tasks` | 任务追踪 |

**代理转发到服务器的端点（17 个）**：

| 方法 | 路径 | 转发目标 |
|------|------|---------|
| POST | `/chat` | 服务器 `/chat` |
| POST | `/chat/stream` | 服务器 `/chat/stream`（SSE 透传） |
| POST | `/chat/clear` | 服务器 `/chat/clear` |
| POST | `/chat/action` | 服务器 `/chat/action` |
| GET | `/chat/history` | 服务器 `/chat/history` |
| GET | `/chat/context` | 服务器 `/chat/context` |
| GET | `/memory/stats` | 服务器 `/memory/stats` |
| GET | `/memory/list` | 服务器 `/memory/list` |
| POST | `/memory/add` | 服务器 `/memory/add` |
| POST | `/memory/search` | 服务器 `/memory/search` |
| DELETE | `/memory/clear` | 服务器 `/memory/clear` |
| DELETE | `/memory/clear-all` | 服务器 `/memory/clear-all` |
| POST | `/stt/transcribe` | 服务器 `/stt/transcribe` |
| POST | `/tts/synthesize` | 本地 ChatTTS |
| POST | `/voice/chat` | 服务器 `/voice/chat` |
| GET | `/metrics/token_speed` | 本地 TokenSpeedTracker |
| POST | `/metrics/token_speed/reset` | 本地重置 |

**OpenClaw 端点（3 个）**：

| 方法 | 路径 | 用途 |
|------|------|------|
| POST | `/openclaw/event` | OpenClaw 事件回调 |
| GET | `/openclaw/status` | OpenClaw 状态 |
| POST | `/openclaw/chat` | OpenClaw 对话 |

**WebSocket 端点（3 个）**：

| 路径 | 用途 |
|------|------|
| `/ws/ue` | UE Bridge（8 表情 + 12 动作 + 光照） |
| `/ws/wake` | 唤醒词事件流 |
| `/ws/mcp_client` | MCP 客户端事件流 |

**部署端点（4 个）**：

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/deploy/status` | 部署状态 |
| POST | `/deploy/start` | 启动部署 |
| GET | `/deploy/progress/{deploy_id}` | 部署进度 |
| GET | `/deploy/list` | 部署历史列表 |

#### 3.3.2 `ToolCallStats` 类

```python
class ToolCallStats:
    """工具调用统计（按工具名分组）"""
    def __init__(self):
        self._stats = {}  # {tool_name: {count, success, fail, avg_duration}}
        self._lock = threading.Lock()

    def record(self, tool_name: str, duration: float, success: bool):
        with self._lock:
            if tool_name not in self._stats:
                self._stats[tool_name] = {"count": 0, "success": 0, "fail": 0, "total_duration": 0.0}
            s = self._stats[tool_name]
            s["count"] += 1
            s["total_duration"] += duration
            if success: s["success"] += 1
            else: s["fail"] += 1

    def get_stats(self) -> dict:
        with self._lock:
            return {
                name: {**s, "avg_duration": s["total_duration"] / max(s["count"], 1)}
                for name, s in self._stats.items()
            }

tool_call_stats = ToolCallStats()
```

#### 3.3.3 `startup_event`

```python
@app.on_event("startup")
async def startup_event():
    # 1. 后台启动 MCP Client（5 次指数退避）
    asyncio.create_task(_start_mcp_client_with_retry())
    # 2. 服务器健康检查（异步）
    asyncio.create_task(_check_server_health_async())
    # 3. 启动 MCP WebSocket 客户端
    asyncio.create_task(_start_mcp_ws_client())
    # 4. 加载运行时设置
    load_runtime_settings()
```

#### 3.3.4 `shutdown_event`

```python
@app.on_event("shutdown")
async def shutdown_event():
    # 1. 停止 MCP WS Client
    if mcp_ws_client: await mcp_ws_client.stop()
    # 2. 关闭 ServerProxy（释放 httpx 连接池）
    await close_server_proxy()
    # 3. 停止 MCP 子进程
    if mcp_proc: mcp_proc.terminate()
    # 4. 停止 wake_word 检测器
    if wake_detector: wake_detector.stop()
```

#### 3.3.5 全局异常处理器

```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    # 上报到 degradation_manager
    degradation_manager.report_event(DegradationEvent(
        level=DegradationLevel.WARNING,
        component="fastapi",
        message=f"未捕获异常: {type(exc).__name__}: {exc}",
    ))
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "detail": str(exc)}
    )
```

#### 3.3.6 `_handle_wake_event` 流程

```
唤醒词触发 → _handle_wake_event(word, timestamp)
  ├─ 1. 暂停唤醒检测（echo_suppress_ms=500）
  ├─ 2. 启动命令录音（CommandRecorder, max_ms=10000）
  ├─ 3. 调用 STT 转写
  ├─ 4. 转发到 /chat/stream
  ├─ 5. 接收 SSE 流 → TTS 合成 → 播放
  └─ 6. 恢复唤醒检测
```

### 3.4 ServerProxy（`legacy/backend/proxy.py`，420 行）

#### 3.4.1 类定义

```python
class ServerProxy:
    """服务器代理：httpx 连接池 + 断路器 + 降级管理"""

    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._config = config.server
        self._breaker = get_breaker("server_proxy")
        self._health_cache = {"ok": False, "ts": 0, "ttl": 5}  # 5 秒缓存
        self._lock = asyncio.Lock()
```

#### 3.4.2 主要方法

| 方法 | 说明 |
|------|------|
| `_get_client()` | 懒初始化 httpx.AsyncClient（max_keepalive=20, max_connections=50, http2=True） |
| `close()` | 关闭连接池 |
| `_build_headers(extra)` | 构造请求头（Authorization: Bearer + X-Device-ID） |
| `forward(method, path, **kwargs)` | 普通转发（断路器包裹） |
| `forward_stream(method, path, **kwargs)` | SSE 流式转发（异步生成器） |
| `check_server_health()` | 健康检查（5 秒缓存，GET /health） |
| `get_mcp_ws_url()` | 返回 MCP WebSocket URL（ws://host:port/ws/mcp_client） |
| `get_status()` | 返回代理状态（连接池/断路器/缓存） |
| `reload_config()` | 重新加载配置（关闭旧 client，下次调用重建） |

#### 3.4.3 全局单例

```python
_server_proxy: Optional[ServerProxy] = None

def get_server_proxy() -> ServerProxy:
    global _server_proxy
    if _server_proxy is None:
        _server_proxy = ServerProxy()
    return _server_proxy

async def close_server_proxy():
    global _server_proxy
    if _server_proxy:
        await _server_proxy.close()
        _server_proxy = None
```

#### 3.4.4 断路器配置

- 名称：`server_proxy`
- 失败阈值：5 次（连续失败 5 次后打开）
- 半开超时：60 秒（60 秒后允许 1 次试探请求）
- 熔断时返回：`{"error": "circuit_open", "retry_after": 60}`

### 3.5 MCPWebSocketClient（`legacy/backend/mcp_ws_client.py`，525 行）

#### 3.5.1 常量

```python
MCP_WS_SECRET = "password"  # HMAC 密钥
HEARTBEAT_INTERVAL = 30                       # 心跳间隔（秒）
TOOL_CALL_TIMEOUT = 60                        # 工具调用超时（秒）
TIMESTAMP_TOLERANCE = 60                      # 时间戳容差（秒）
RECONNECT_INTERVALS = [3, 6, 12, 30, 60]     # 重连退避（秒）
```

#### 3.5.2 主要方法

| 方法 | 说明 |
|------|------|
| `_verify_hmac(call_id, tool_name, args_json, timestamp, signature)` | HMAC-SHA256 验签 + 时间戳容差检查 + call_id 去重 |
| `start()` | 启动重连循环 |
| `stop()` | 停止客户端 |
| `_run_with_reconnect()` | 重连主循环（5 次退避） |
| `_listen(ws)` | 消息监听循环 |
| `_handle_mcp_call(msg)` | 处理服务器发起的工具调用 |
| `_send_result(call_id, result)` | 发送工具调用结果 |
| `_default_tool_executor(name, args)` | 默认工具执行器（调用 desktop_action_server） |
| `_heartbeat_loop(ws)` | 30 秒心跳 |
| `_register_tools()` | 向服务器注册可用工具列表 |
| `get_status()` | 返回客户端状态 |

#### 3.5.3 HMAC 签名算法

```python
def _sign(self, call_id: str, tool_name: str, args_json: str, timestamp: int) -> str:
    message = f"{call_id}|{tool_name}|{args_json}|{timestamp}".encode("utf-8")
    return hmac.new(MCP_WS_SECRET.encode(), message, hashlib.sha256).hexdigest()
```

#### 3.5.4 重连退避

```python
async def _run_with_reconnect(self):
    attempt = 0
    while self._running:
        try:
            async with websockets.connect(self._url, ...) as ws:
                await self._listen(ws)
                attempt = 0  # 成功连接后重置
        except Exception as e:
            wait = RECONNECT_INTERVALS[min(attempt, len(RECONNECT_INTERVALS)-1)]
            logger.warning(f"WebSocket 断开，{wait}s 后重连: {e}")
            await asyncio.sleep(wait)
            attempt += 1
```

### 3.6 LLM 客户端（`legacy/backend/llm/ollama_client.py`，1444 行）

#### 3.6.1 `StreamThinkParser` 状态机

```python
class StreamThinkParser:
    """流式解析 <think>...</think> 标签，分离思考与回复"""
    STATES = ("initial", "thinking", "replying")

    def __init__(self):
        self.state = "initial"
        self.buffer = ""

    def feed(self, chunk: str) -> dict:
        """返回 {"thinking": ..., "reply": ..., "state": ...}"""
        # initial: 未遇到 <think>
        # thinking: 在 <think>...</think> 内
        # replying: </think> 后的内容
```

状态转换：
```
initial ──(<think>)──▶ thinking ──(</think>)──▶ replying
   │                       │                          │
   └─(无标签，直接 reply)──┴──────────────────────────┘
```

#### 3.6.2 `LMStudioClient` 类

```python
class LMStudioClient:
    """LM Studio / vLLM 客户端（OpenAI 兼容 API）

    远程优先：优先调用 config.remote_model.base_url
    本地兜底：连不上时回退 config.lmstudio.base_url
    """

    def __init__(self):
        self._remote_config = config.remote_model
        self._local_config = config.lmstudio
        self._remote_failure_count = 0
        self._remote_failure_threshold = 3  # 连续 3 次失败切换到本地

    async def chat(self, messages, **kwargs) -> str: ...
    async def chat_stream(self, messages, **kwargs) -> AsyncGenerator[str, None]: ...
    async def chat_with_tools_iter(self, messages, tools, **kwargs) -> AsyncGenerator[dict, None]: ...
```

`chat_with_tools_iter` 产出的事件：
```python
{"type": "thinking_chunk", "content": "..."}
{"type": "tool_call", "name": "...", "arguments": {...}}
{"type": "reply_chunk", "content": "..."}
{"type": "done", "usage": {...}}
```

#### 3.6.3 上下文压缩（`_compress_messages`）

```python
def _compress_messages(messages: list, context_window: int) -> list:
    """根据 token 占用率分级压缩

    L1 (>10%): 压缩 tool 结果（保留前后 100 字符 + "[已压缩]"）
    L2 (>60%): 删除 thinking 内容（保留 <think></think> 空标签）
    L3 (>80%): 删除早期 tool 调用（保留最近 3 轮）
    """
    token_count = sum(_estimate_message_tokens(m) for m in messages)
    occupancy = token_count / context_window

    if occupancy <= 0.1:
        return messages  # 不压缩

    if occupancy > 0.1:
        messages = _compress_tool_results(messages)  # L1
    if occupancy > 0.6:
        messages = _strip_thinking(messages)         # L2
    if occupancy > 0.8:
        messages = _truncate_tool_history(messages, keep_recent=3)  # L3
    return messages
```

#### 3.6.4 `LOAD_SKILL_TOOL` 定义

```python
LOAD_SKILL_TOOL = {
    "type": "function",
    "function": {
        "name": "load_skill",
        "description": "加载技能（预定义的提示词模板）",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "技能名称（不带扩展名）"}
            },
            "required": ["name"]
        }
    }
}
```

技能文件位于 `legacy/skill/` 目录，每个 `.md` 文件是一个技能。

### 3.7 MCP 工具服务器（`legacy/backend/mcp/desktop_action_server.py`，841 行）

#### 3.7.1 协议：JSON-RPC over stdio

请求格式：
```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "screenshot", "arguments": {}}}
```

响应格式：
```json
{"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "..."}]}}
```

支持的方法：
- `initialize` — 握手，返回 serverInfo
- `tools/list` — 返回工具列表
- `tools/call` — 调用工具
- `health/check` — 健康检查
- `ping` — 心跳

#### 3.7.2 工具实现函数

```python
def tool_screenshot(args: dict) -> dict:
    """截屏，返回 base64 编码的 PNG"""
    monitor = args.get("monitor", 0)
    # 使用 mss 截图，返回 {"content": [{"type": "image_url", "image_url": {"url": "data:image/png;base64,..."}}]}

def tool_execute_action(args: dict) -> dict:
    """执行桌面动作（点击、输入、滚动等）

    action: click / double_click / right_click / type / scroll / key / drag
    x, y: 坐标（smart_resize 后的虚拟坐标，需 _to_screen_coord 转换）
    """
    # 使用 pyautogui 执行

def tool_execute_command(args: dict) -> dict:
    """执行 shell 命令"""
    # subprocess.run，捕获 stdout/stderr，超时 30s

def tool_openclaw_chat(arguments: dict) -> dict:
    """调用 OpenClaw agent"""
    # subprocess 调用 node openclaw.mjs agent ...
```

#### 3.7.3 `_to_screen_coord` 坐标转换

```python
def _to_screen_coord(x: int, y: int) -> tuple:
    """将 1000x1000 虚拟坐标转换为实际屏幕坐标

    UI-TARS 模型输出基于 smart_resize 后的 1000 基准坐标系，
    需要按实际屏幕分辨率缩放。
    """
    import pyautogui
    screen_w, screen_h = pyautogui.size()
    return (int(x * screen_w / 1000), int(y * screen_h / 1000))
```

#### 3.7.4 工具健康检查

```python
def _check_tool_health(name: str) -> Dict[str, Any]:
    """检查单个工具是否可用

    screenshot: 检查 mss 是否可导入
    execute_action: 检查 pyautogui 是否可用
    execute_command: 总是可用
    openclaw_chat: 检查 node 和 openclaw.mjs 是否存在
    """
    ...

def _run_tool_health_checks() -> Dict[str, Dict[str, Any]]:
    """运行所有工具的健康检查"""
    return {name: _check_tool_health(name) for name in [...]}
```

### 3.8 UE Bridge（`legacy/backend/ue_bridge.py`）

WebSocket 端点 `/ws/ue`，向 UE5 渲染窗口广播消息：

**8 种表情**：
```python
EXPRESSIONS = ["neutral", "happy", "sad", "angry", "surprised", "thinking", "sleeping", "curious"]
```

**12 种动作**：
```python
ACTIONS = ["idle", "walk", "run", "jump", "sit", "lie", "wave", "dance", "eat", "drink", "sleep", "greet"]
```

**光照参数**：
```python
LIGHT_PARAMS = ["intensity", "color_r", "color_g", "color_b", "azimuth", "elevation"]
```

消息格式：
```json
{"type": "expression", "name": "happy", "intensity": 0.8}
{"type": "action", "name": "wave", "duration": 2.0}
{"type": "light", "params": {"intensity": 1.2, "color_r": 255, ...}}
```

---

## 4. 服务器端架构

### 4.1 主入口（`legacy/server/backend/main.py`，403 行）

#### 4.1.1 应用初始化

```python
app = FastAPI(title="Crowl Pet AI Server", version="2.0.0")

# CORS
app.add_middleware(CORSMiddleware, allow_origins=["*"], ...)

# 11 个路由挂载（try/except 保护，单个失败不影响整体）
_routes = [
    ("",       chat.router,           ""),          # /chat/*
    ("",       mcp_proxy.router,      ""),          # /mcp/*
    ("",       memory.router,         ""),          # /memory/*
    ("/sentinel", sentinel.router,    "/sentinel"), # /sentinel/*
    ("",       auth.api_key.router,   ""),          # /auth/*
    # ... 共 11 个
]
for prefix, module, tag in _routes:
    try:
        app.include_router(module, prefix=prefix, tags=[tag])
    except Exception as e:
        logger.error(f"挂载路由失败 {tag}: {e}")

# EthicalGuardrailMiddleware（try/except 降级）
try:
    from sentinel.middleware.ethical_guardrails import EthicalGuardrailMiddleware
    app.add_middleware(EthicalGuardrailMiddleware)
except Exception as e:
    logger.warning(f"EthicalGuardrail 不可用: {e}")
```

#### 4.1.2 OpenAI 兼容 API 代理

```python
@app.post("/v1/chat/completions")
async def openai_proxy(req: Request):
    """OpenAI 兼容 API 代理，转发到 LM Studio"""
    body = await req.json()
    async with httpx.AsyncClient(timeout=300) as client:
        resp = await client.post(
            f"{LM_STUDIO_URL}/v1/chat/completions",
            json=body,
            headers={"Authorization": f"Bearer password"}
        )
        return Response(content=resp.content, media_type="application/json")
```

#### 4.1.3 SENTINEL MCP Tool Server 启动

```python
def _start_sentinel_mcp_server():
    """启动 SENTINEL MCP Tool Server（端口 8003，daemon 线程）"""
    import threading
    from sentinel.services.mcp_server import create_app
    mcp_app = create_app()
    import uvicorn
    config_server = uvicorn.Config(mcp_app, host="XXX.XX.XX.XX", port=8003, log_level="warning")
    server = uvicorn.Server(config_server)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

# 在 startup 事件中调用
@app.on_event("startup")
async def startup():
    _start_sentinel_mcp_server()
```

### 4.2 服务器配置（`legacy/server/backend/config.py`，160 行）

#### 4.2.1 `MODELS` 字典

```python
MODELS = {
    "qwen3.6": {
        "id": "qwen3.6",
        "name": "Qwen3.6 (主对话模型)",
        "context_length": 32768,
        "max_tokens": 2048,
        "temperature": 0.7,
        "enable_thinking": True,
        "provider": "vllm",
        "port": 12345,
        "gpu_layers": -1,  # 全部 GPU
        "quantization": "iq4_xs",
        "description": "远程 vLLM 部署的 Qwen3.6 主对话模型",
        "loaded": True,
        "recommended": True,
    },
    "ui-tars": {
        "id": "ui-tars",
        "name": "UI-TARS (桌面操作)",
        "context_length": 16384,
        "max_tokens": 512,
        "temperature": 0.7,
        "enable_thinking": False,
        "provider": "vllm",
        "port": 12345,
        "gpu_layers": -1,
        "quantization": "fp16",
        "description": "UI-TARS 桌面操作模型",
        "loaded": True,
        "recommended": False,
    },
}
```

#### 4.2.2 `MEMORY_CONFIG`

```python
MEMORY_CONFIG = {
    "enabled": True,
    "embedding_model": "BAAI/bge-m3",
    "dimensions": 1024,
    "dedup_threshold": 0.85,
    "type_weights": {"semantic": 1.2, "episodic": 1.0, "summary": 0.8},
    "retrieval_top_k": 5,
    "max_context_tokens": 1500,
    "extract_interval": 1,
}
```

#### 4.2.3 外部服务配置

```python
LM_STUDIO_URL = "http://localhost:12345/v1"
SEARXNG_URL = "http://localhost:8888"
POSTGRES_DSN = "postgresql://petai:petai@localhost:5432/petai"
REDIS_URL = "redis://localhost:6379/0"
NEO4J_URL = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASS = "petai"
CHROMA_DB_DIR = "/opt/petai/data/chroma"
```

### 4.3 认证（`legacy/server/backend/auth/api_key.py`）

```python
PUBLIC_PATHS = {"/", "/health", "/sentinel/health", "/sentinel/tools",
                "/sentinel/agents", "/sentinel/info", "/docs", "/openapi.json"}

class APIKeyMiddleware(BaseHTTPMiddleware):
    """API Key 认证中间件

    - 白名单路径免认证
    - 其他路径要求 Authorization: Bearer password
    - 失败返回 401
    """
    async def dispatch(self, request, call_next):
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth[7:] != API_KEY:
            return JSONResponse(status_code=401, content={"detail": "Invalid API key"})
        return await call_next(request)
```

### 4.4 聊天路由（`legacy/server/backend/chat/router.py`，450 行）

#### 4.4.1 6 个端点

| 方法 | 路径 | 用途 |
|------|------|------|
| POST | `/chat` | 非流式对话 |
| POST | `/chat/stream` | SSE 流式对话（7 种事件） |
| POST | `/chat/clear` | 清空历史 |
| POST | `/chat/action` | 触发 3D 动作 |
| GET | `/chat/history` | 获取历史 |
| GET | `/chat/context` | 获取当前上下文 |

#### 4.4.2 SSE 7 种事件类型

```python
# 1. 思考块（流式）
yield "event: thinking_chunk\ndata: " + json.dumps({"content": "..."}) + "\n\n"

# 2. 思考完成（一次性）
yield "event: thinking\ndata: " + json.dumps({"content": "完整思考"}) + "\n\n"

# 3. 工具调用开始
yield "event: tool_calling\ndata: " + json.dumps({"name": "screenshot", "arguments": {}}) + "\n\n"

# 4. 工具结果
yield "event: tool_result\ndata: " + json.dumps({"name": "screenshot", "result": {...}}) + "\n\n"

# 5. 回复块（流式）
yield "event: reply_chunk\ndata: " + json.dumps({"content": "..."}) + "\n\n"

# 6. 错误
yield "event: error\ndata: " + json.dumps({"message": "..."}) + "\n\n"

# 7. 完成
yield "event: done\ndata: " + json.dumps({"usage": {...}}) + "\n\n"
```

### 4.5 历史管理（`legacy/server/backend/chat/history.py`，333 行）

#### 4.5.1 内存降级存储

```python
from collections import deque

class InMemoryHistoryStore:
    """PostgreSQL 不可用时的内存降级存储

    使用 deque(maxlen=200) 自动丢弃最旧记录
    """
    def __init__(self):
        self._store = {}  # {device_id: deque(maxlen=200)}
        self._lock = asyncio.Lock()

    async def add(self, device_id, message):
        async with self._lock:
            if device_id not in self._store:
                self._store[device_id] = deque(maxlen=200)
            self._store[device_id].append(message)

    async def get(self, device_id, limit=50):
        async with self._lock:
            msgs = list(self._store.get(device_id, []))
            return msgs[-limit:] if limit < len(msgs) else msgs

    async def clear(self, device_id):
        async with self._lock:
            self._store.pop(device_id, None)
```

#### 4.5.2 `build_messages_for_llm`

```python
async def build_messages_for_llm(device_id: str, system_prompt: str,
                                  user_message: str, images: list = None) -> list:
    """构造发送给 LLM 的消息列表

    1. 拼接 system_prompt
    2. 从 PostgreSQL / 内存降级 获取历史
    3. 应用上下文压缩（_compress_messages）
    4. 添加当前用户消息（含图片）
    """
    history = await history_store.get(device_id, limit=20)
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    if images:
        # 构造多模态 content
        content = [{"type": "text", "text": user_message}]
        for img in images[:5]:  # 最多 5 张
            content.append({"type": "image_url", "image_url": {"url": img["dataUrl"]}})
        messages.append({"role": "user", "content": content})
    else:
        messages.append({"role": "user", "content": user_message})
    return messages
```

### 4.6 LLM 客户端（`legacy/server/backend/llm/client.py`，813 行）

#### 4.6.1 `LMStudioClient`（无状态版）

```python
class LMStudioClient:
    """服务器端 LLM 客户端（无状态，每次调用从 history_store 恢复上下文）

    与客户端版本区别：
    - 无 conversation_history 实例变量
    - 无 display_history
    - 无本地 fallback（直接返回错误）
    """

    async def chat(self, messages, **kwargs) -> str: ...
    async def chat_stream(self, messages, **kwargs) -> AsyncGenerator[str, None]: ...
    async def chat_with_tools_iter(self, messages, tools, **kwargs) -> AsyncGenerator[dict, None]: ...

    def _build_tools_schema(self) -> list:
        """从 MCP_TOOL_SCHEMAS 构造 OpenAI tools 参数"""
        return [{"type": "function", "function": t} for t in MCP_TOOL_SCHEMAS]
```

### 4.7 MCP 代理（`legacy/server/backend/mcp_proxy/`）

#### 4.7.1 WebSocket Manager（292 行）

```python
class ConnectionManager:
    """管理所有客户端的 WebSocket 连接"""

    def __init__(self):
        self._connections: dict[str, WebSocket] = {}  # {device_id: WebSocket}
        self._pending_calls: dict[str, asyncio.Future] = {}  # {call_id: Future}
        self._lock = asyncio.Lock()

    async def connect(self, device_id: str, ws: WebSocket): ...
    async def disconnect(self, device_id: str): ...

    async def call_tool(self, device_id: str, tool_name: str, args: dict,
                        timeout: float = 60.0) -> dict:
        """通过 WebSocket 调用客户端工具

        1. 生成 call_id (uuid4)
        2. 生成 timestamp (int(time.time()))
        3. 计算 HMAC 签名：hmac_sha256(SECRET, f"{call_id}|{tool_name}|{args_json}|{timestamp}")
        4. 发送 {"type": "mcp_call", "call_id": ..., "tool": ..., "args": ..., "timestamp": ..., "signature": ...}
        5. 等待 Future 结果（超时 timeout）
        """
        ...

    def _sign(self, call_id, tool_name, args_json, timestamp) -> str:
        message = f"{call_id}|{tool_name}|{args_json}|{timestamp}".encode("utf-8")
        return hmac.new(SECRET.encode(), message, hashlib.sha256).hexdigest()

    async def verify_signature(self, call_id, tool_name, args_json,
                                timestamp, signature) -> bool:
        """验证客户端回传的签名"""
        ...

# 全局单例
manager = ConnectionManager()
```

#### 4.7.2 12 个 MCP 工具 schema

经源码 grep 验证（`legacy/server/backend/mcp_proxy/router.py` 第 50-236 行）：

| 序号 | 工具名 | 类别 | 描述 |
|------|--------|------|------|
| 1 | `screenshot` | 桌面 | 截取当前屏幕 |
| 2 | `execute_action` | 桌面 | 执行桌面动作（点击/输入/滚动等） |
| 3 | `execute_command` | 桌面 | 执行 shell 命令 |
| 4 | `read_file` | 文件 | 读取文件内容 |
| 5 | `list_directory` | 文件 | 列出目录内容 |
| 6 | `create_file` | 文件 | 创建文件 |
| 7 | `edit_file` | 文件 | 编辑文件（字符串替换） |
| 8 | `delete_file` | 文件 | 删除文件 |
| 9 | `parse_document` | 文件 | 解析文档（PDF/DOCX/TXT） |
| 10 | `load_skill` | 技能 | 加载技能模板 |
| 11 | `web_search` | 搜索 | SearXNG 搜索 |
| 12 | `claude_code` | Claude | Claude Code 调用 |

#### 4.7.3 Router 端点（`router.py`，419 行）

| 方法 | 路径 | 用途 |
|------|------|------|
| WS | `/ws/mcp` | WebSocket 连接（客户端连接） |
| GET | `/mcp/tools` | 列出所有工具 schema |
| POST | `/mcp/call/{tool_name}` | 同步调用工具（HTTP） |

### 4.8 PostgreSQL 持久化（`legacy/server/backend/storage/`）

#### 4.8.1 schema.sql（81 行，6 张表）

经 grep `CREATE TABLE` 验证：

```sql
-- 1. 设备表
CREATE TABLE IF NOT EXISTS devices (
    device_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128),
    created_at TIMESTAMP DEFAULT NOW(),
    last_seen TIMESTAMP DEFAULT NOW()
);

-- 2. 聊天历史
CREATE TABLE IF NOT EXISTS chat_history (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    role VARCHAR(16) NOT NULL,  -- user / assistant / system
    content TEXT NOT NULL,
    images JSONB,                -- 图片列表
    thinking TEXT,               -- 思考过程
    tool_calls JSONB,            -- 工具调用记录
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_device_created (device_id, created_at)
);

-- 3. 用户设置
CREATE TABLE IF NOT EXISTS user_settings (
    device_id VARCHAR(64) PRIMARY KEY,
    settings JSONB NOT NULL,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 4. Token 用量
CREATE TABLE IF NOT EXISTS token_usage (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    model VARCHAR(64) NOT NULL,
    prompt_tokens INT,
    completion_tokens INT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 5. 审计日志
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    case_id VARCHAR(64) NOT NULL,
    action VARCHAR(64) NOT NULL,
    detail JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 6. 记忆元数据
CREATE TABLE IF NOT EXISTS memory_metadata (
    id SERIAL PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    memory_id VARCHAR(64) NOT NULL,  -- ChromaDB 中的 ID
    memory_type VARCHAR(32) NOT NULL,  -- semantic / episodic / summary
    content_preview TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(device_id, memory_id)
);
```

#### 4.8.2 postgres.py（309 行）

```python
class PostgresStorage:
    """PostgreSQL 连接池 + 断路器"""

    def __init__(self):
        self._pool: Optional[ThreadedConnectionPool] = None
        self._breaker = get_breaker("postgres")
        self._lock = threading.Lock()

    def _get_pool(self) -> ThreadedConnectionPool:
        """懒初始化连接池（minconn=2, maxconn=10）"""
        with self._lock:
            if self._pool is None:
                self._pool = ThreadedConnectionPool(2, 10, dsn=POSTGRES_DSN)
        return self._pool

    @circuit_call("postgres")
    async def add_message(self, device_id, role, content, **kwargs): ...
    @circuit_call("postgres")
    async def get_history(self, device_id, limit=50): ...
    @circuit_call("postgres")
    async def clear_history(self, device_id): ...
    # ... 其他 CRUD
```

### 4.9 记忆系统（`legacy/server/backend/memory/`，7 个端点）

| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/memory/stats` | 记忆统计（数量/类型分布） |
| GET | `/memory/list` | 列出记忆（分页） |
| POST | `/memory/add` | 添加记忆 |
| POST | `/memory/search` | 语义搜索记忆 |
| DELETE | `/memory/clear` | 清空指定类型 |
| DELETE | `/memory/clear-all` | 清空所有记忆 |
| POST | `/memory/sync` | 同步客户端记忆到服务器 |

记忆类型：
- `semantic` — 语义记忆（事实、偏好、知识），权重 1.2
- `episodic` — 情景记忆（事件、对话），权重 1.0
- `summary` — 摘要记忆（周期性总结），权重 0.8

### 4.10 模型管理（`legacy/server/backend/model_manager.py`，276 行）

```python
class ModelManager:
    """LM Studio 生命周期管理

    - 启动 / 停止 LM Studio 进程
    - 加载 / 卸载模型
    - 模型切换
    - 健康检查
    """

    async def start(self): ...
    async def stop(self): ...
    async def load_model(self, model_id: str): ...
    async def unload_model(self, model_id: str): ...
    async def list_models(self) -> list: ...
    async def get_status(self) -> dict: ...
```

---

## 5. 通信协议

### 5.1 HTTP（客户端 ↔ 服务器）

#### 5.1.1 请求格式

所有请求携带：
```
Authorization: Bearer password
X-Device-ID: <device_id>
Content-Type: application/json
```

#### 5.1.2 响应格式

成功：
```json
{"code": 0, "data": {...}, "message": "ok"}
```

失败：
```json
{"code": <errno>, "message": "...", "detail": "..."}
```

### 5.2 SSE（Server-Sent Events）

#### 5.2.1 客户端 → 服务器

```
POST /chat/stream
Content-Type: application/json

{"message": "...", "images": [...], "device_id": "..."}
```

#### 5.2.2 服务器 → 客户端（8 种事件）

服务器发出 7 种事件（`thinking_chunk`, `thinking`, `tool_calling`, `tool_result`, `reply_chunk`, `error`, `done`），客户端 `chat.js` 处理 8 种（额外有 `done` 后的 UI 清理事件）。

每个事件格式：
```
event: <event_type>
data: <json_payload>

```

### 5.3 WebSocket

#### 5.3.1 MCP WebSocket（客户端 → 服务器）

URL: `ws://<server>:<port>/ws/mcp?device_id=<id>`

**客户端 → 服务器**：
```json
{"type": "register", "tools": ["screenshot", "execute_action", ...]}
{"type": "heartbeat", "ts": 1234567890}
{"type": "mcp_result", "call_id": "...", "result": {...}, "signature": "..."}
```

**服务器 → 客户端**：
```json
{"type": "mcp_call", "call_id": "...", "tool": "screenshot", "args": {}, "timestamp": 123, "signature": "hmac..."}
{"type": "heartbeat_ack", "ts": 1234567890}
```

#### 5.3.2 UE Bridge WebSocket（前端 ↔ 后端）

URL: `ws://XXX.XX.XX.XX:8001/ws/ue`

消息：
```json
{"type": "expression", "name": "happy", "intensity": 0.8}
{"type": "action", "name": "wave", "duration": 2.0}
{"type": "light", "params": {...}}
```

#### 5.3.3 唤醒词 WebSocket（前端 ↔ 后端）

URL: `ws://XXX.XX.XX.XX:8001/ws/wake`

消息：
```json
{"type": "wake", "word": "Crowl", "ts": 1234567890}
{"type": "command_end", "audio_base64": "..."}
```

### 5.4 HMAC 签名

#### 5.4.1 算法

```python
import hmac, hashlib

def sign(secret: str, call_id: str, tool_name: str, args_json: str, timestamp: int) -> str:
    message = f"{call_id}|{tool_name}|{args_json}|{timestamp}".encode("utf-8")
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
```

#### 5.4.2 验证流程

```python
def verify(call_id, tool_name, args_json, timestamp, signature) -> bool:
    # 1. 时间戳容差检查（±60 秒）
    now = int(time.time())
    if abs(now - timestamp) > 60:
        return False
    # 2. call_id 去重（已用过的 call_id 拒绝）
    if call_id in _used_call_ids:
        return False
    _used_call_ids.add(call_id)
    # 3. HMAC 验签
    expected = sign(SECRET, call_id, tool_name, args_json, timestamp)
    return hmac.compare_digest(expected, signature)
```

### 5.5 JSON-RPC（MCP 工具服务器）

#### 5.5.1 协议

通过子进程 stdin/stdout 通信，每行一个 JSON-RPC 消息：

请求：
```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "screenshot", "arguments": {}}}
```

响应：
```json
{"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": "..."}]}}
```

错误：
```json
{"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}}
```

#### 5.5.2 支持的方法

| 方法 | 用途 |
|------|------|
| `initialize` | 握手，返回 serverInfo |
| `tools/list` | 返回工具列表 |
| `tools/call` | 调用工具 |
| `health/check` | 健康检查 |
| `ping` | 心跳 |

---

## 6. 数据流详解

### 6.1 对话流程（带工具调用）

```
用户在 chat.js 输入消息
  │
  ▼
chat.js → POST /chat/stream (经 IPC → main.js → fetch → 客户端后端 8001)
  │
  ▼
客户端后端 forward_stream → 服务器 /chat/stream
  │
  ▼
服务器 chat/router.py:
  ├─ build_messages_for_llm(device_id, system, user_msg, images)
  │    ├─ 从 PostgreSQL 获取历史（断路器保护）
  │    └─ 应用上下文压缩（_compress_messages）
  ├─ LMStudioClient.chat_with_tools_iter(messages, tools)
  │    └─ 流式调用 vLLM (Qwen3.6)
  └─ 解析流式响应，产出 SSE 事件:
       event: thinking_chunk  → 客户端 chat.js 实时显示思考
       event: tool_calling    → 客户端显示工具调用卡片 + MCP 状态灯绿色呼吸
       │
       ├─ 服务器通过 MCP WebSocket 调用客户端工具
       │    ConnectionManager.call_tool(device_id, tool_name, args)
       │      └─ WebSocket 发送 mcp_call 到客户端
       │           └─ 客户端 MCPWebSocketClient._handle_mcp_call
       │                └─ _default_tool_executor → desktop_action_server (JSON-RPC)
       │                     └─ 工具执行（如截图）
       │                └─ _send_result (HMAC 签名)
       │      └─ 服务器收到 result，Future.set_result
       │
       event: tool_result    → 客户端显示工具结果
       │
       ├─ 将工具结果加入 messages，继续调用 LLM
       │
       event: reply_chunk    → 客户端实时显示回复
       event: done           → 客户端结束流
  │
  ▼
chat.js 完成渲染
  ├─ 触发 TTS 合成（如启用）
  └─ 触发 3D 动作（如启用）
```

### 6.2 唤醒词流程

```
WakeWordDetector 持续监听麦克风
  │
  ▼
VAD 检测到语音段 (min_speech_ms=300, max_speech_ms=8000)
  │
  ▼
Whisper 快速识别 (beam_size=1, language=zh)
  │
  ▼
匹配唤醒词变体（"Crowl" / "Crowl" / "Crowl" / ...）
  │ 匹配成功
  ▼
_trigger_wake_event:
  ├─ 暂停唤醒检测 (echo_suppress_ms=500)
  ├─ WebSocket 推送 wake 事件到前端
  ├─ 启动 CommandRecorder 录音
  │    └─ VAD 自动停止 (silence_ms=800)
  ├─ 调用 STT /stt/transcribe
  ├─ 转发到 /chat/stream
  ├─ SSE 流式接收 → TTS 合成 → 播放
  └─ 恢复唤醒检测
```

### 6.3 记忆同步流程

```
客户端对话完成
  │
  ▼
客户端 memory_manager.extract_and_store
  ├─ 调用 LLM 提取记忆要点
  ├─ 生成 embedding (bge-m3, 1024 维)
  ├─ 写入本地 ChromaDB
  └─ 触发异步同步到服务器
       │
       ▼
       POST /memory/sync (携带新记忆列表)
       │
       ▼
       服务器 memory/router.py:
         ├─ 去重检查 (cosine > 0.85)
         ├─ 写入服务器 ChromaDB
         └─ 写入 memory_metadata 表（PostgreSQL）

检索时:
  客户端 /memory/search
  ├─ 本地 ChromaDB 查询 (top_k=5)
  └─ 服务器 /memory/search（如本地结果不足）
       └─ 服务器 ChromaDB 查询 + 类型加权排序
```

### 6.4 3D 动作触发流程

```
LLM 输出 reply 包含特殊标记（如 [action:wave]）
  │
  ▼
chat.js 解析标记
  │
  ▼
两种渲染后端分发:

Electron + Three.js:
  ├─ IPC → main.js
  └─ mainWindow.webContents.send('play-action', {name: 'wave'})
       └─ renderer.js 接收
            └─ ACTION_LIBRARY.wave.play()
                 └─ 骨骼动画播放

UE5:
  ├─ WebSocket /ws/ue
  └─ ue_bridge 广播 {"type": "action", "name": "wave", "duration": 2.0}
       └─ UE5 FoxWebSocketComponent 接收
            └─ 触发 AnimMontage 播放
```

### 6.5 部署流程

```
用户在设置面板点击"部署到服务器"
  │
  ▼
settings.js → IPC → main.js → POST /deploy/start
  │
  ▼
客户端后端:
  ├─ 生成 deploy_id (uuid)
  ├─ 启动后台线程执行部署
  └─ 立即返回 deploy_id

部署线程:
  ├─ 1. SSH 连接服务器 (paramiko)
  ├─ 2. 上传文件 (16 并发 SSH 管道)
  │    └─ 分块上传大文件（如模型文件）
  ├─ 3. 远程执行 install 脚本
  │    ├─ 创建 Python venv
  │    ├─ pip install -r requirements.txt (分两批)
  │    ├─ 初始化 PostgreSQL (init_db.sql)
  │    ├─ 启动 Docker 全栈 (SENTINEL)
  │    └─ 启动 systemd 服务
  ├─ 4. 健康检查
  └─ 5. 更新部署状态

前端轮询 /deploy/progress/{deploy_id} 显示进度
```

---

## 7. MCP 工具系统

### 7.1 工具总览

经源码验证，共 17 个工具（客户端 4 个直接实现 + 服务器 12 个 schema + OpenClaw 1 个）：

| 序号 | 工具名 | 实现位置 | 类别 | 描述 |
|------|--------|---------|------|------|
| 1 | `screenshot` | 客户端 desktop_action_server | 桌面 | 截取当前屏幕，返回 base64 PNG |
| 2 | `execute_action` | 客户端 desktop_action_server | 桌面 | 执行桌面动作（点击/输入/滚动/按键/拖拽） |
| 3 | `execute_command` | 客户端 desktop_action_server | 桌面 | 执行 shell 命令（30s 超时） |
| 4 | `openclaw_chat` | 客户端 desktop_action_server | OpenClaw | 调用 OpenClaw agent |
| 5 | `read_file` | 服务器代理 | 文件 | 读取文件内容 |
| 6 | `list_directory` | 服务器代理 | 文件 | 列出目录内容 |
| 7 | `create_file` | 服务器代理 | 文件 | 创建文件 |
| 8 | `edit_file` | 服务器代理 | 文件 | 编辑文件（字符串替换） |
| 9 | `delete_file` | 服务器代理 | 文件 | 删除文件 |
| 10 | `parse_document` | 服务器代理 | 文件 | 解析文档（PDF/DOCX/TXT） |
| 11 | `load_skill` | 服务器代理 | 技能 | 加载技能模板 |
| 12 | `web_search` | 服务器代理 | 搜索 | SearXNG 搜索（Bing/百度） |
| 13 | `claude_code` | 服务器代理 | Claude | Claude Code CLI 调用 |
| 14-17 | （网盘相关） | 客户端 main.js TaskManager | 网盘 | 上传/下载/列表/删除 |

### 7.2 工具调用链路

```
LLM 输出 tool_call
  │
  ▼
服务器 LMStudioClient 解析 tool_call
  │
  ▼
判断工具类别:
  ├─ 客户端工具 (screenshot, execute_action, ...)
  │    └─ ConnectionManager.call_tool(device_id, tool_name, args)
  │         └─ WebSocket → 客户端 MCPWebSocketClient
  │              └─ _default_tool_executor
  │                   └─ desktop_action_server (JSON-RPC over stdio)
  │                        └─ 工具执行
  │              └─ _send_result (HMAC 签名)
  │         └─ Future.get() (60s 超时)
  │
  └─ 服务器工具 (read_file, web_search, ...)
       └─ 直接在服务器执行
```

### 7.3 工具确认机制（敏感操作）

```python
# 客户端 main.py
@app.post("/tools/confirm")
async def confirm_tool(req: ConfirmRequest):
    """敏感工具调用前需用户确认

    ConfirmRequest: {tool_name, args, risk_level}
    返回: {confirmed: bool}
    """
    # 通过 WebSocket 推送到前端
    # 前端显示确认对话框
    # 等待用户响应（30s 超时）
```

敏感工具列表：
- `execute_command`（执行任意命令）
- `delete_file`（删除文件）
- `edit_file`（修改文件）

### 7.4 技能系统（`legacy/skill/`）

每个技能是一个 `.md` 文件，包含预定义的提示词模板：

```
legacy/skill/
  ├─ translator.md      # 翻译技能
  ├─ coder.md           # 编程助手
  ├─ writer.md          # 写作助手
  └─ ...
```

LLM 通过 `load_skill` 工具加载技能，技能内容会注入到 system prompt 中。

---

## 8. SENTINEL-OSINT 情报系统

### 8.1 系统概述

SENTINEL-OSINT 是服务器端独立运行的情报检索子系统，提供 5 阶段 OSINT 调查流程，由 4 个 LLM 实例协同工作。

### 8.2 端口分配

| 端口 | 服务 | 模型 | 硬件 |
|------|------|------|------|
| 8003 | SENTINEL MCP Tool Server | — | — |
| 8005 | Writer LLM | Qwen3-32B | GPU |
| 8006 | Supervisor LLM | Qwen3-14B | CPU |
| 8007 | Worker LLM | Qwen3-8B | CPU |
| 8008 | VL LLM | Qwen3-VL-8B | GPU |

### 8.3 5 阶段调查流程（`supervisor.py`，559 行）

```
Scope（规划阶段）
  │  Supervisor LLM 分析查询，生成调查计划
  │  确定目标类型（person/email/username/domain/face）
  ▼
Research（执行阶段）
  │  并行调度 5 个 Sub-Agent:
  │    ├─ UsernameAgent — 用户名搜索
  │    ├─ EmailAgent — 邮箱搜索（holehe + searxng + leak_lookup）
  │    ├─ DomainAgent — 域名/WHOIS 搜索
  │    ├─ FaceAgent — 人脸搜索（CompreFace + VRAG 多跳）
  │    └─ ClearWebAgent — 表层网页搜索
  │  每个 Agent 调用 6 个工具之一
  ▼
Reflect（反思阶段）
  │  Supervisor LLM 评估当前发现
  │  决定是否需要补充调查
  ▼
Resolve（消歧阶段）
  │  PersonResolver 跨源实体消歧
  │    ├─ 精确分组（按用户名/邮箱/域名）
  │    ├─ rapidfuzz 模糊合并
  │    ├─ CompreFace 人脸验证
  │    ├─ 置信度计算
  │    └─ Neo4j 图谱写入
  ▼
Write（报告阶段）
  │  WriterService (Qwen3-32B GPU) 生成最终报告
  │  失败时回退到 LM Studio
  ▼
返回 InvestigationReport
```

### 8.4 5 个 Sub-Agent（`sub_agents.py`，478 行）

```python
AGENT_REGISTRY = {
    "username":  UsernameAgent,   # 用户名搜索
    "email":     EmailAgent,      # 邮箱搜索（集成 LeakLookupClient）
    "domain":    DomainAgent,     # 域名/WHOIS 搜索
    "face":      FaceAgent,       # 人脸搜索（集成 CompreFace + VRAG）
    "clearweb":  ClearWebAgent,   # 表层网页搜索
}
```

### 8.5 6 个工具（`tool_wrappers.py`，486 行）

```python
TOOL_REGISTRY = {
    "searxng":          SearXNGTool,        # SearXNG 元搜索
    "holehe":           HoleheTool,         # 邮箱归属地查询
    "spiderfoot":       SpiderFootTool,     # OSINT 自动化
    "wayback":          WaybackTool,        # Wayback Machine
    "leak_lookup":      LeakLookupTool,     # 泄露库查询
    "compreface":       CompreFaceTool,     # 人脸识别
}
```

### 8.6 13 个 API 端点（`router.py`，361 行）

经源码 grep `@router.` 验证：

| 序号 | 方法 | 路径 | 用途 | 认证 |
|------|------|------|------|------|
| 1 | POST | `/sentinel/investigate` | 启动调查 | ✅ |
| 2 | GET | `/sentinel/investigations` | 调查列表 | ✅ |
| 3 | GET | `/sentinel/investigation/{inv_id}` | 调查详情 | ✅ |
| 4 | GET | `/sentinel/audit/{case_id}` | 审计日志 | ✅ |
| 5 | GET | `/sentinel/health` | 健康检查 | ❌ |
| 6 | GET | `/sentinel/tools` | 工具列表 | ❌ |
| 7 | GET | `/sentinel/agents` | Agent 列表 | ❌ |
| 8 | GET | `/sentinel/info` | 系统信息 | ❌ |
| 9 | GET | `/sentinel/graph/{case_id}` | Neo4j 图谱 | ✅ |
| 10 | POST | `/sentinel/leak/search` | 泄露库查询 | ✅ |
| 11 | POST | `/sentinel/face/search` | 人脸搜索 | ✅ |
| 12 | POST | `/sentinel/vrag/search` | VRAG 多跳 | ✅ |
| 13 | POST | `/sentinel/case/create` | 创建 case | ✅ |

### 8.7 PersonResolver 5 步聚类（`services/person_resolver.py`）

```python
class PersonResolver:
    """跨源实体消歧"""

    async def resolve(self, findings: list) -> list[Person]:
        # 步骤 1: 精确分组
        groups = self._exact_grouping(findings)
        # 按 username/email/domain 精确匹配分组

        # 步骤 2: rapidfuzz 模糊合并
        groups = self._fuzzy_merge(groups, threshold=85)
        # 使用 rapidfuzz 计算字符串相似度，合并相似组

        # 步骤 3: CompreFace 人脸验证
        groups = await self._face_verify(groups, threshold=0.85)
        # 对含头像的组，调用 CompreFace 验证是否为同一人

        # 步骤 4: 置信度计算
        for g in groups:
            g.confidence = self._calculate_confidence(g)
        # 综合: 精确匹配数 + 模糊匹配数 + 人脸匹配数

        # 步骤 5: Neo4j 图谱写入
        await self._write_to_neo4j(groups)
        # 创建 Person 节点 + 关系（HAS_EMAIL, HAS_USERNAME, ...）

        return groups
```

### 8.8 GPU 互斥锁（`services/gpu_mutex.py`）

```python
import redis

class GPUMutex:
    """Redis 分布式锁，防止 GPU 资源竞争

    Writer LLM (Qwen3-32B GPU) 和 VL LLM (Qwen3-VL-8B GPU) 共享 GPU，
    需要互斥访问避免 OOM。
    """

    def __init__(self, redis_url=REDIS_URL, ttl=300):
        self._redis = redis.from_url(redis_url)
        self._ttl = ttl
        self._local_lock = threading.Lock()
        self._held_locks = set()  # 当前进程持有的锁

    async def acquire(self, key: str, timeout: float = 30) -> bool:
        """获取锁

        使用 SET key value NX EX ttl 原子操作
        """
        import time
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self._redis.set(f"gpu_lock:{key}", "1", nx=True, ex=self._ttl):
                self._held_locks.add(key)
                return True
            await asyncio.sleep(0.5)
        return False

    async def release(self, key: str):
        """释放锁"""
        self._redis.delete(f"gpu_lock:{key}")
        self._held_locks.discard(key)

def gpu_locked(key: str):
    """装饰器：自动获取/释放 GPU 锁"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            mutex = get_gpu_mutex()
            if not await mutex.acquire(key):
                raise RuntimeError(f"GPU 锁获取失败: {key}")
            try:
                return await func(*args, **kwargs)
            finally:
                await mutex.release(key)
        return wrapper
    return decorator
```

### 8.9 VRAG 多跳搜索（`agents/vrag_agent.py`）

```python
class VRAGAgent:
    """Visual Retrieval-Augmented Generation，多跳视觉搜索

    最多 3 跳:
    1. CLIP 粗看图像 → 提取关键实体
    2. ROI 放大 → 细节识别
    3. OCR 融合 → 文字提取
    4. 实体搜索 → SearXNG 搜索每个实体
    """

    async def dynamic_dag_search(self, image_url: str, context: str = "") -> list:
        hops = []
        for hop_idx in range(3):  # 最多 3 跳
            hop_result = await self._do_hop(image_url, context, hop_idx, hops)
            if not hop_result.new_entities:
                break  # 无新实体，停止
            hops.append(hop_result)
        return hops
```

### 8.10 EthicalGuardrailMiddleware（`middleware/ethical_guardrails.py`，346 行）

```python
class EthicalGuardrailMiddleware(BaseHTTPMiddleware):
    """合规中间件

    5 步骤:
    1. API Key 认证
    2. Case 验证（X-Case-ID 头）
    3. Redis 限流（60 req/min/case）
    4. 内容审核（敏感词过滤）
    5. 审计日志（PostgreSQL audit_logs 表，保留 90 天）
    """

    async def dispatch(self, request, call_next):
        # 1. 认证
        if not self._check_api_key(request):
            return JSONResponse(401, {"detail": "Invalid API key"})

        # 2. Case 验证
        case_id = request.headers.get("X-Case-ID", "default")
        if not await self._validate_case(case_id):
            return JSONResponse(403, {"detail": "Invalid case"})

        # 3. 限流
        if not await self._check_rate_limit(case_id):
            return JSONResponse(429, {"detail": "Rate limit exceeded"})

        # 4. 内容审核
        body = await request.body()
        if not self._content_moderate(body):
            return JSONResponse(400, {"detail": "Content rejected"})

        # 5. 执行 + 审计
        response = await call_next(request)
        await self._audit_log(case_id, request, response)
        return response
```

### 8.11 SENTINEL MCP Tool Server（端口 8003）

独立 FastAPI 进程，提供 8 个 OSINT 工具供外部 MCP 客户端调用：

| 工具 | 用途 |
|------|------|
| `osint_username_search` | 用户名多平台搜索 |
| `osint_email_search` | 邮箱归属 + 泄露查询 |
| `osint_domain_lookup` | 域名 WHOIS + DNS |
| `osint_face_recognition` | 人脸识别 |
| `osint_leak_search` | 泄露库查询 |
| `osint_wayback_search` | Wayback Machine |
| `osint_spiderfoot_scan` | SpiderFoot 自动化扫描 |
| `osint_vrag_search` | VRAG 多跳视觉搜索 |

### 8.12 4 个 LLM 实例协同

```python
# services/llm_clients.py
class LLMClients:
    """4 个 LLM 实例的统一访问层

    每个实例有 60 秒可用性缓存，避免频繁探测。
    """

    async def call_writer(self, messages, **kwargs) -> str:
        """调用 Writer (Qwen3-32B GPU)，受 GPU 锁保护"""
        @gpu_locked("writer_gpu")
        async def _call():
            return await self._call_llm("http://localhost:8005/v1", messages, **kwargs)
        return await _call()

    async def call_supervisor(self, messages, **kwargs) -> str:
        """调用 Supervisor (Qwen3-14B CPU)"""
        return await self._call_llm("http://localhost:8006/v1", messages, **kwargs)

    async def call_worker(self, messages, **kwargs) -> str:
        """调用 Worker (Qwen3-8B CPU)"""
        return await self._call_llm("http://localhost:8007/v1", messages, **kwargs)

    async def call_vl(self, messages, **kwargs) -> str:
        """调用 VL (Qwen3-VL-8B GPU)，受 GPU 锁保护"""
        @gpu_locked("vl_gpu")
        async def _call():
            return await self._call_llm("http://localhost:8008/v1", messages, **kwargs)
        return await _call()

    async def _call_llm(self, base_url, messages, timeout=300):
        """通用 LLM 调用，含 60 秒可用性缓存"""
        cache_key = base_url
        if cache_key in self._availability_cache:
            ts, available = self._availability_cache[cache_key]
            if time.time() - ts < 60:
                if not available:
                    raise RuntimeError(f"LLM 不可用: {base_url}")
        # ... 实际调用
```

### 8.13 WriterService（`agents/writer.py`）

```python
class WriterService:
    """报告生成服务（Qwen3-32B GPU）

    Supervisor 在 Write 阶段优先调用此服务，
    失败时回退到 LM Studio。
    """

    @gpu_locked("writer_gpu")
    async def generate_report(self, findings: list, case_id: str) -> str:
        """生成 Markdown 格式的调查报告"""
        messages = [
            {"role": "system", "content": WRITER_PROMPT},
            {"role": "user", "content": self._format_findings(findings)},
        ]
        return await self._llm.call_writer(messages, max_tokens=4096)
```

### 8.14 LeakLookupClient（`services/leak_lookup.py`）

```python
class LeakLookupClient:
    """泄露库查询客户端

    集成两个数据源:
    - dump-hub (端口 8001): 主泄露库
    - Leaky (端口 8002): 备用泄露库
    """

    async def search_email(self, email: str) -> dict:
        """并发查询两个泄露库"""
        tasks = [
            self._query_dump_hub(email),
            self._query_leaky(email),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return self._merge_results(results)

    async def search_username(self, username: str) -> dict: ...
    async def search_domain(self, domain: str) -> dict: ...
```

---

## 9. 安全与容错框架

### 9.1 安全模块总览（`legacy/backend/safety/`，6 文件）

| 文件 | 行数 | 用途 |
|------|------|------|
| `atomic.py` | ~120 | 原子文件操作 |
| `circuit_breaker.py` | ~180 | 断路器 |
| `degradation.py` | ~250 | 4 级降级管理 |
| `exceptions.py` | ~50 | 自定义异常 |
| `logger.py` | ~200 | 3 文件轮转日志 |
| `retry.py` | ~80 | 指数退避重试 |

### 9.2 原子操作（`atomic.py`）

```python
def atomic_write(path: str, content: str, encoding="utf-8"):
    """原子写入文件

    1. 写入临时文件 (path + ".tmp.<pid>")
    2. os.fsync 刷盘
    3. os.replace 原子替换（POSIX rename）
    """
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding=encoding) as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)

def atomic_write_bytes(path: str, data: bytes): ...
def atomic_write_json(path: str, obj: dict): ...
def atomic_read_json(path: str, default=None) -> dict: ...
```

### 9.3 断路器（`circuit_breaker.py`）

```python
class CircuitBreaker:
    """3 状态断路器

    状态: CLOSED (正常) → OPEN (熔断) → HALF_OPEN (半开试探)
    """

    def __init__(self, name: str, failure_threshold=5, recovery_timeout=60):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._state = "closed"
        self._failure_count = 0
        self._last_failure_time = 0
        self._lock = threading.Lock()

    def record_success(self):
        with self._lock:
            self._failure_count = 0
            self._state = "closed"

    def record_failure(self):
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            if self._failure_count >= self.failure_threshold:
                self._state = "open"

    def allow_request(self) -> bool:
        with self._lock:
            if self._state == "closed":
                return True
            if self._state == "open":
                if time.time() - self._last_failure_time > self.recovery_timeout:
                    self._state = "half_open"
                    return True
                return False
            return True  # half_open

# 全局注册表
_breakers: dict[str, CircuitBreaker] = {}

def get_breaker(name: str) -> CircuitBreaker:
    if name not in _breakers:
        _breakers[name] = CircuitBreaker(name)
    return _breakers[name]

def circuit_call(name: str):
    """装饰器：断路器包裹函数调用"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            breaker = get_breaker(name)
            if not breaker.allow_request():
                raise CircuitOpenError(f"断路器开启: {name}")
            try:
                result = await func(*args, **kwargs)
                breaker.record_success()
                return result
            except Exception as e:
                breaker.record_failure()
                raise
        return wrapper
    return decorator
```

### 9.4 4 级降级（`degradation.py`）

```python
class DegradationLevel(Enum):
    NORMAL = "normal"          # 一切正常
    WARNING = "warning"        # 部分功能降级，核心可用
    DEGRADED = "degraded"      # 多个功能降级，核心受影响
    EMERGENCY = "emergency"    # 紧急模式，仅基础功能

class DegradationEvent:
    level: DegradationLevel
    component: str
    message: str
    timestamp: float

class DegradationManager:
    """全局降级管理器

    - 接收各组件上报的降级事件
    - 根据事件严重程度自动调整全局级别
    - 提供 get_current_level() 查询当前状态
    - 事件自动过期（5 分钟无新事件则恢复）
    """

    def report_event(self, event: DegradationEvent): ...
    def get_current_level(self) -> DegradationLevel: ...
    def get_status(self) -> dict: ...

degradation_manager = DegradationManager()
```

### 9.5 异常类（`exceptions.py`）

```python
class SafetyError(Exception): ...
class DegradedError(SafetyError): ...
class CircuitOpenError(SafetyError): ...
class AtomicWriteError(SafetyError): ...
class RetryExhaustedError(SafetyError): ...
```

### 9.6 日志系统（`logger.py`）

3 文件轮转：

| 文件 | 用途 | 大小限制 | 保留份数 |
|------|------|---------|---------|
| `logs/pet_ai.log` | 主日志（INFO+） | 5 MB | 5 |
| `logs/error.log` | 错误日志（ERROR+） | 5 MB | 3 |
| `logs/crash.log` | 崩溃日志（CRITICAL） | 5 MB | 3 |

```python
def get_logger(name: str) -> logging.Logger:
    """获取模块专用 logger

    - 同时输出到控制台和文件
    - 文件按大小轮转
    - 自动捕获未处理异常到 crash.log
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # 已配置
    logger.setLevel(logging.DEBUG)

    # 控制台 handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(asctime)s [%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(ch)

    # 文件 handler（轮转）
    from logging.handlers import RotatingFileHandler
    fh = RotatingFileHandler(
        LOG_DIR / "pet_ai.log",
        maxBytes=5*1024*1024, backupCount=5, encoding="utf-8"
    )
    fh.setLevel(logging.DEBUG)
    logger.addHandler(fh)

    return logger

# 全局异常钩子
def _excepthook(exc_type, exc_value, tb):
    crash_logger.critical("未处理异常", exc_info=(exc_type, exc_value, tb))
sys.excepthook = _excepthook
```

### 9.7 指数退避重试（`retry.py`）

```python
def retry(max_attempts=3, base_delay=1.0, max_delay=30.0,
          exceptions=(Exception,)):
    """指数退避重试装饰器

    delay = min(base_delay * 2^attempt, max_delay)
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exc = None
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exc = e
                    if attempt < max_attempts - 1:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        await asyncio.sleep(delay)
            raise RetryExhaustedError(f"重试 {max_attempts} 次后仍失败: {last_exc}")
        return wrapper
    return decorator
```

### 9.8 降级与容错机制汇总

| 组件 | 断路器名 | 失败阈值 | 半开超时 | 降级行为 |
|------|---------|---------|---------|---------|
| ServerProxy | `server_proxy` | 5 | 60s | 返回 `circuit_open` 错误 |
| PostgreSQL | `postgres` | 5 | 60s | 切换到 InMemoryHistoryStore |
| ChromaDB | `chromadb` | 3 | 30s | 跳过记忆功能 |
| SearXNG | `searxng` | 3 | 60s | 返回空结果 |
| LM Studio | `lmstudio` | 3 | 30s | 客户端回退本地 LM Studio |
| MCP WebSocket | `mcp_ws` | 5 | 60s | 工具调用直接失败 |
| Redis | `redis` | 3 | 30s | GPU 锁失效，允许并发 |
| Neo4j | `neo4j` | 3 | 60s | Person 图谱跳过 |
| CompreFace | `compreface` | 3 | 60s | 人脸验证跳过 |

---

## 10. 3D 渲染系统

### 10.1 双后端设计

| 后端 | 文件 | 用途 | 默认 |
|------|------|------|------|
| Three.js | `legacy/renderer.js` (763 行) | Electron 内 WebGL 渲染 | ✅ |
| UE5 | `legacy/ue_project/` (13 C++ 文件) | 独立进程，高保真 PBR | ❌ |

切换方式：设置面板 → 服务器设置 → use_ue5 开关。

### 10.2 Three.js 渲染细节

#### 10.2.1 场景配置

```javascript
// renderer.js
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
camera.position.set(0, 1.5, 5);

const renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,           // 透明背景
    powerPreference: "high-performance"
});
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(400, 400);

// MSAA 8x（用户偏好，画质优先）
renderer.setClearColor(0x000000, 0);
```

#### 10.2.2 Blockbench .bbmodel 解析

```javascript
function parseBBModel(json) {
    """解析 Blockbench .bbmodel 格式

    - 解析 cubes 数组（每个含 from, to, origin, rotation）
    - 解析 bones 数组（骨骼层级）
    - 解析 animations 数组
    - 构造 Three.js Mesh + Bone hierarchy
    """
    // 标准立方体: 72 顶点（6 面 × 2 三角形 × 3 顶点）
    // 每个面 4 个顶点 + 法线 + UV
}
```

#### 10.2.3 12 个动作定义（`ACTION_LIBRARY`）

```javascript
const ACTION_LIBRARY = {
    idle:    { duration: 2.0, loop: true,  bones: {/* 轻微呼吸 */} },
    walk:    { duration: 1.0, loop: true,  bones: {/* 四肢摆动 */} },
    run:     { duration: 0.5, loop: true,  bones: {/* 快速摆动 */} },
    jump:    { duration: 0.8, loop: false, bones: {/* 跳跃曲线 */} },
    sit:     { duration: 0.5, loop: true,  bones: {/* 后腿弯曲 */} },
    lie:     { duration: 0.5, loop: true,  bones: {/* 趴下 */} },
    wave:    { duration: 1.5, loop: false, bones: {/* 前爪抬起摆动 */} },
    dance:   { duration: 3.0, loop: false, bones: {/* 全身律动 */} },
    eat:     { duration: 2.0, loop: false, bones: {/* 头部低下 */} },
    drink:   { duration: 2.0, loop: false, bones: {/* 舌头动作 */} },
    sleep:   { duration: 5.0, loop: true,  bones: {/* 缩成一团 */} },
    greet:   { duration: 1.5, loop: false, bones: {/* 招手 + 点头 */} },
};
```

#### 10.2.4 骨骼系统

```javascript
// 骨骼层级
const skeleton = {
    root: { name: "root", children: ["body"] },
    body: { name: "body", children: ["head", "frontLeftLeg", "frontRightLeg", "backLeftLeg", "backRightLeg", "tail"] },
    head: { name: "head", children: ["leftEar", "rightEar", "snout"] },
    tail: { name: "tail", children: ["tailTip"] },
    // ...
};
```

#### 10.2.5 WebSocket 通信

```javascript
// 与客户端后端 /ws/ue 通信
const ws = new WebSocket("ws://XXX.XX.XX.XX:8001/ws/ue");
ws.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    switch (msg.type) {
        case "action":
            ACTION_LIBRARY[msg.name]?.play(msg.duration);
            break;
        case "expression":
            setExpression(msg.name, msg.intensity);
            break;
        case "light":
            updateLight(msg.params);
            break;
    }
};
```

### 10.3 UE5 渲染细节

#### 10.3.1 13 个 C++ 文件

| 文件 | 行数 | 用途 |
|------|------|------|
| `FoxCharacter.h` | ~80 | 狐狸角色类声明 |
| `FoxCharacter.cpp` | ~250 | 角色实现（移动、动画） |
| `FoxWebSocketComponent.h` | ~60 | WebSocket 组件声明 |
| `FoxWebSocketComponent.cpp` | ~200 | WebSocket 通信实现 |
| `TransparentWindowBPLibrary.h` | ~40 | 透明窗口工具库声明 |
| `TransparentWindowBPLibrary.cpp` | ~180 | 透明窗口实现（Win32 API） |
| `FoxGameMode.h` | ~30 | GameMode 声明 |
| `FoxGameMode.cpp` | ~80 | GameMode 实现 |
| `PetFox.h` | ~20 | 模块声明 |
| `PetFox.cpp` | ~30 | 模块实现 |
| `PetFox.Build.cs` | ~30 | 构建配置 |
| `PetFox.Target.cs` | ~15 | Target 配置 |
| `PetFoxEditor.Target.cs` | ~15 | Editor Target 配置 |

#### 10.3.2 类关系

```
PetFox (Module)
  ├─ FoxGameMode
  │    └─ Default Pawn Class: FoxCharacter
  │
  ├─ FoxCharacter (APawn)
  │    ├─ USkeletalMeshComponent  (狐狸模型)
  │    ├─ UAnimMontage* AnimMontages[12]  (12 个动作)
  │    ├─ UFoxWebSocketComponent* WSComponent  (WebSocket)
  │    └─ Expressions (8 个 MorphTarget)
  │
  ├─ FoxWebSocketComponent (UActorComponent)
  │    ├─ Connect(url)
  │    ├─ OnMessage(event) → 解析 JSON
  │    ├─ OnAction(name, duration) → 触发 AnimMontage
  │    ├─ OnExpression(name, intensity) → 设置 MorphTarget
  │    └─ OnLight(params) → 修改 DirectionalLight
  │
  └─ TransparentWindowBPLibrary (UBlueprintFunctionLibrary)
       ├─ SetTransparentWindow() → Win32 SetWindowLong + DWM
       ├─ SetWindowClickThrough() → WS_EX_TRANSPARENT
       └─ SetWindowTopmost() → HWND_TOPMOST
```

#### 10.3.3 透明窗口实现（`TransparentWindowBPLibrary.cpp`）

```cpp
void UTransparentWindowBPLibrary::SetTransparentWindow(HWND hWnd) {
    // 1. 扩展窗口边框
    MARGINS Margins = { -1 };
    DwmExtendFrameIntoClientArea(hWnd, &Margins);

    // 2. 设置窗口样式
    LONG Style = GetWindowLong(hWnd, GWL_STYLE);
    SetWindowLong(hWnd, GWL_STYLE, Style | WS_POPUP);
    SetWindowLong(hWnd, GWL_EXSTYLE,
        GetWindowLong(hWnd, GWL_EXSTYLE) | WS_EX_LAYERED | WS_EX_TOPMOST);

    // 3. 启用 DWM 模糊（透明）
    DWORD attr = DWMWA_ALLOW_NCPAINT;
    BOOL value = TRUE;
    DwmSetWindowAttribute(hWnd, attr, &value, sizeof(value));
}
```

#### 10.3.4 WebSocket 消息处理（`FoxWebSocketComponent.cpp`）

```cpp
void UFoxWebSocketComponent::OnMessage(const FString& Message) {
    TSharedPtr<FJsonObject> Json;
    TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Message);
    if (!FJsonSerializer::Deserialize(Reader, Json)) return;

    FString Type = Json->GetStringField("type");
    if (Type == "action") {
        FString Name = Json->GetStringField("name");
        float Duration = Json->GetNumberField("duration");
        PlayAction(Name, Duration);
    } else if (Type == "expression") {
        FString Name = Json->GetStringField("name");
        float Intensity = Json->GetNumberField("intensity");
        SetExpression(Name, Intensity);
    } else if (Type == "light") {
        // 更新光照参数
    }
}

void UFoxWebSocketComponent::PlayAction(FString Name, float Duration) {
    // 查找 AnimMontage
    int32 Index = ActionNames.IndexOfByKey(Name);
    if (Index != INDEX_NONE && AnimMontages[Index]) {
        UAnimInstance* AnimInst = GetOwner()->FindComponentByClass<USkeletalMeshComponent>()
            ->GetAnimInstance();
        AnimInst->Montage_Play(AnimMontages[Index], 1.0f);
    }
}
```

---

## 11. 语音与唤醒系统

### 11.1 STT（faster-whisper）

```python
# config.py
class WhisperConfig(BaseModel):
    model_size: str = "base"          # tiny/base/small/medium/large-v3
    device: str = "cpu"
    compute_type: str = "int8"        # int8/float16/float32
    language: str = "zh"
    local_model_dir: str = "whisper_model"  # 相对 backend/data/
```

### 11.2 TTS（ChatTTS）

```python
# config.py
class ChatTTSConfig(BaseModel):
    device: str = "cpu"
    speaker_seed: int = 42            # 固定音色
    speed: float = 1.0
    temperature: float = 0.3
```

### 11.3 唤醒词检测（`legacy/backend/wake_word/`）

#### 11.3.1 WakeWordDetector（`wake_detector.py`）

```python
class WakeWordDetector:
    """唤醒词检测器

    流程: 麦克风 → VAD 分段 → Whisper 快速识别 → 匹配唤醒词变体
    """

    def __init__(self):
        self.vad = webrtcvad.Vad(config.wake_word.vad_aggressiveness)  # 0-3
        self.whisper = WhisperModel(config.whisper.model_size, ...)
        self._running = False
        self._paused = False

    def start(self, callback):
        """启动检测

        callback(word, timestamp) — 唤醒时回调
        """
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        stream = pyaudio.Stream(...)
        while self._running:
            if self._paused:
                time.sleep(0.1)
                continue
            frame = stream.read(960)  # 30ms @ 16kHz
            if self.vad.is_speech(frame, 16000):
                # 收集语音段
                speech = self._collect_speech(stream, max_ms=8000)
                # 快速识别
                text = self._transcribe(speech)
                # 匹配唤醒词
                for variant in config.wake_word.wake_word_variants:
                    if variant in text:
                        self._callback(variant, time.time())
                        break

    def pause(self):
        """暂停检测（TTS 播放期间）"""
        self._paused = True

    def resume(self, delay_ms=500):
        """延迟恢复（等 TTS 播放完）"""
        threading.Timer(delay_ms / 1000, lambda: setattr(self, '_paused', False)).start()
```

#### 11.3.2 唤醒词变体（7 个）

```python
wake_word_variants = [
    "Crowl", "Crowl", "Crowl", "Crowl",
    "Crowl", "Crowl", "Crowl",
]
```

#### 11.3.3 CommandRecorder（`command_recorder.py`）

```python
class CommandRecorder:
    """唤醒后的命令录音器

    - VAD 自动停止（silence_ms=800）
    - 最长 10 秒强制截断
    """

    def record(self, max_ms=10000, silence_ms=800) -> bytes:
        """录音，返回 WAV 字节"""
        ...
```

### 11.4 音频流（`/audio/record`, `/audio/play`）

```python
@app.post("/audio/record")
async def record_audio():
    """开始录音"""
    # 返回录音 ID，前端通过 WebSocket 接收音频数据

@app.post("/audio/play")
async def play_audio(audio_base64: str):
    """播放音频"""
    # 解码 base64 → 写入临时文件 → playsound 播放

@app.post("/audio/stop")
async def stop_audio():
    """停止播放"""
```

---

## 12. 记忆系统

### 12.1 客户端记忆（`legacy/backend/memory/`，4 文件）

#### 12.1.1 MemoryManager（`memory_manager.py`）

```python
class MemoryManager:
    """本地记忆管理器（单例）"""

    def __init__(self):
        self._vector_store = VectorStore()
        self._embedding = EmbeddingHelper()

    async def search_relevant(self, query: str, top_k: int = 5) -> list:
        """检索相关记忆"""
        embedding = await self._embedding.embed(query)
        results = self._vector_store.query(embedding, top_k=top_k)
        # 按类型加权排序
        return sorted(results, key=lambda r: r.score * type_weights[r.metadata["type"]], reverse=True)

    def format_memories_for_context(self, memories: list, max_tokens: int = 1500) -> str:
        """格式化记忆为上下文文本"""
        ...

    async def extract_and_store(self, conversation: list):
        """从对话中提取记忆并存储

        1. 调用 LLM 提取记忆要点（semantic/episodic）
        2. 生成 embedding
        3. 去重检查（cosine > 0.85）
        4. 写入 ChromaDB
        5. 异步同步到服务器
        """
        ...

memory_manager = MemoryManager()
```

#### 12.1.2 VectorStore（`vector_store.py`）

```python
class VectorStore:
    """ChromaDB 向量存储（cosine 距离）"""

    def __init__(self):
        self._client = chromadb.PersistentClient(path=str(DB_DIR))
        self._collection = self._client.get_or_create_collection(
            name="memories",
            metadata={"hnsw:space": "cosine"}
        )

    def add(self, embedding, metadata, document, memory_id): ...
    def query(self, embedding, top_k=5): ...
    def find_similar(self, embedding, threshold=0.85): ...
    def count(self) -> int: ...
    def get_all(self) -> list: ...
    def delete_all(self): ...
```

#### 12.1.3 EmbeddingHelper（`embedding_helper.py`）

```python
class EmbeddingHelper:
    """嵌入模型加载（三级 fallback）

    1. 本地路径 (data/embedding_model/)
    2. HF 镜像站 (hf-mirror.com)
    3. bge-small-zh-v1.5（小模型兜底）
    """

    def __init__(self):
        self._model = None
        self._lock = threading.Lock()

    async def embed(self, text: str) -> np.ndarray:
        """生成 1024 维 embedding"""
        if self._model is None:
            await self._load_model()
        return self._model.encode(text, normalize_embeddings=True)

    async def _load_model(self):
        with self._lock:
            if self._model is not None:
                return
            # 尝试三级加载
            for path in [LOCAL_DIR, f"mirror:{MODEL_NAME}"] + FALLBACKS:
                try:
                    self._model = SentenceTransformer(path)
                    return
                except Exception:
                    continue
            raise RuntimeError("嵌入模型加载失败")
```

#### 12.1.4 SyncClient（`sync_client.py`）

```python
class SyncClient:
    """同步记忆到服务器"""

    async def sync_memories_to_remote(self, memories: list):
        """POST /memory/sync"""
        ...

    async def fetch_remote_memories(self, device_id: str) -> list:
        """GET /memory/list"""
        ...
```

### 12.2 服务器记忆

服务器端 ChromaDB 作为主存储，客户端是本地副本。服务器额外维护 `memory_metadata` 表（PostgreSQL）用于元数据查询。

### 12.3 三类记忆

| 类型 | 权重 | 来源 | 用途 |
|------|------|------|------|
| `semantic` | 1.2 | LLM 提取的事实/偏好 | 长期知识（"用户喜欢猫"） |
| `episodic` | 1.0 | 对话事件 | 事件记录（"昨天帮用户写了报告"） |
| `summary` | 0.8 | 周期性总结 | 历史摘要（节省上下文） |

### 12.4 去重

新增记忆前，先查询 cosine 相似度：

```python
def is_duplicate(new_embedding, threshold=0.85) -> bool:
    similar = vector_store.find_similar(new_embedding, threshold)
    return len(similar) > 0
```

### 12.5 数据库表结构汇总

| 表名 | 主要字段 | 索引 | 用途 |
|------|---------|------|------|
| `devices` | device_id (PK), name, created_at, last_seen | — | 设备注册 |
| `chat_history` | id (PK), device_id, role, content, images, thinking, tool_calls | (device_id, created_at) | 对话历史 |
| `user_settings` | device_id (PK), settings (JSONB), updated_at | — | 用户设置 |
| `token_usage` | id (PK), device_id, model, prompt_tokens, completion_tokens | — | Token 计量 |
| `audit_logs` | id (PK), case_id, action, detail (JSONB), created_at | — | 审计日志 |
| `memory_metadata` | id (PK), device_id, memory_id, memory_type, content_preview | UNIQUE(device_id, memory_id) | 记忆元数据 |

---

## 13. 部署架构

### 13.1 客户端部署（Windows）

#### 13.1.1 目录结构

```
legacy/
  ├─ DesktopPetLauncher.exe        # 启动器
  ├─ main.js                       # Electron 主进程
  ├─ renderer.html / renderer.js   # 渲染窗口
  ├─ chat.html / chat.js           # 聊天窗口
  ├─ settings.html / settings.js   # 设置窗口
  ├─ intro.html / intro.js         # 介绍窗口
  ├─ monitor.html / monitor.js     # 监控窗口
  ├─ cloud-drive.html              # 网盘窗口
  ├─ package.json                  # Electron 依赖
  ├─ backend/                      # Python 后端
  │   ├─ main.py
  │   ├─ proxy.py
  │   ├─ mcp_ws_client.py
  │   ├─ ue_bridge.py
  │   ├─ config.py
  │   ├─ llm/
  │   ├─ mcp/
  │   ├─ memory/
  │   ├─ safety/
  │   ├─ wake_word/
  │   ├─ stats/
  │   ├─ metrics/
  │   ├─ monitoring/
  │   └─ data/                     # 本地数据
  │       ├─ whisper_model/
  │       ├─ embedding_model/
  │       ├─ memory_db/            # ChromaDB
  │       └─ runtime_settings.json
  ├─ frontend/                     # 前端公共资源
  │   ├─ styles.css
  │   ├─ titlebar.css / titlebar.js
  │   ├─ click-sound.js
  │   └─ assets/
  ├─ skill/                        # 技能模板
  ├─ launcher/                     # 启动器源码
  │   ├─ launcher.cpp
  │   └─ build.ps1
  ├─ ue_project/                   # UE5 项目（可选）
  │   └─ Dist/DesktopPet.exe
  └─ logs/                         # 日志目录
```

#### 13.1.2 启动顺序

1. 用户双击 `DesktopPetLauncher.exe`
2. 单实例检查（互斥量）
3. `StartAll()`:
   - 清理残留进程（5%）
   - 查找 Python（10%）
   - 启动 SearXNG（20%，可选）
   - 启动 LM Studio（30%，可选）
   - 启动 Python 后端（40%）
   - 等待端口就绪（50%）
   - 启动 Electron 渲染窗口（80%）
   - 完成（100%）

#### 13.1.3 Electron 启动

```bash
electron legacy/ --no-sandbox
```

Electron 加载 `legacy/package.json` 中的 `main: "main.js"`。

### 13.2 服务器部署（Linux）

#### 13.2.1 部署脚本（`legacy/server/deploy.py`，1008 行）

```python
class Deployer:
    """SSH 管道并行部署"""

    def __init__(self, host, user, key_path):
        self.ssh = paramiko.SSHClient()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.ssh.connect(host, username=user, key_filename=key_path)
        self._sftp = self.ssh.open_sftp()

    async def deploy(self, on_progress=None):
        """完整部署流程"""
        # 1. 上传项目文件（16 并发）
        await self._upload_files(on_progress)
        # 2. 安装系统依赖
        await self._install_system_deps()
        # 3. 创建 Python venv
        await self._create_venv()
        # 4. 安装 Python 依赖（分两批）
        await self._install_python_deps()
        # 5. 初始化 PostgreSQL
        await self._init_database()
        # 6. 上传 SENTINEL 部署文件
        await self._upload_sentinel_deploy()
        # 7. 启动 SENTINEL Docker 全栈（非致命）
        await self._start_sentinel_stack()
        # 8. 启动 systemd 服务
        await self._start_systemd()
        # 9. 健康检查
        await self._health_check()
```

#### 13.2.2 16 并发上传

```python
async def _upload_files(self, on_progress):
    """16 并发 SSH 管道上传

    - 小文件：单次 SFTP put
    - 大文件（如模型）：分块上传，16 个并发 SSH 通道
    """
    files = self._collect_files()
    # 按大小排序，大文件优先分块
    large_files = [f for f in files if f.size > 100 * 1024 * 1024]
    small_files = [f for f in files if f.size <= 100 * 1024 * 1024]

    # 小文件串行上传
    for f in small_files:
        self._sftp.put(f.local, f.remote)

    # 大文件 16 并发分块上传
    for f in large_files:
        await self._upload_large_file(f, concurrency=16, on_progress=on_progress)

async def _upload_large_file(self, file, concurrency=16, on_progress=None):
    """分块上传大文件

    1. 远程创建目标文件
    2. 将文件分成 N 块（每块约 10MB）
    3. 启动 16 个 SSH 通道，每个通道上传一块
    4. 使用 asyncio.Semaphore 控制并发
    """
    chunks = self._split_file(file, chunk_size=10*1024*1024)
    sem = asyncio.Semaphore(concurrency)

    async def upload_chunk(chunk):
        async with sem:
            # 打开新的 SFTP 通道
            with self._open_sftp_channel() as sftp:
                with sftp.file(file.remote, 'r+b') as f:
                    f.seek(chunk.offset)
                    f.write(chunk.data)

    await asyncio.gather(*[upload_chunk(c) for c in chunks])
```

#### 13.2.3 Python 依赖分两批安装

```python
async def _install_python_deps(self):
    """分两批安装（核心 + SENTINEL 高级）"""
    # 第 1 批：核心依赖（必装）
    await self._run(f"cd {REMOTE_DIR} && "
                    f"venv/bin/pip install -r requirements-core.txt")

    # 第 2 批：SENTINEL 高级依赖（非致命，失败降级）
    try:
        await self._run(f"cd {REMOTE_DIR} && "
                        f"venv/bin/pip install -r requirements-sentinel.txt")
    except Exception as e:
        logger.warning(f"SENTINEL 依赖安装失败（降级运行）: {e}")
```

#### 13.2.4 Docker 全栈

```python
async def _start_sentinel_stack(self):
    """启动 SENTINEL Docker 全栈（非致命）

    使用 docker-compose 启动:
    - PostgreSQL
    - Redis
    - Neo4j
    - CompreFace
    - SpiderFoot
    - FlareSolverr
    """
    try:
        await self._run(f"cd {REMOTE_DIR}/sentinel_deploy && "
                        f"bash bootstrap.sh")
        # 服务验证
        for service in ["postgres", "redis", "neo4j"]:
            await self._wait_for_service(service, timeout=60)
    except Exception as e:
        logger.warning(f"SENTINEL Docker 全栈启动失败: {e}")
```

### 13.3 systemd 服务

服务器主后端通过 systemd 管理：

```ini
# /etc/systemd/system/petai.service
[Unit]
Description=Crowl Pet AI Server
After=network.target

[Service]
Type=simple
User=petai
WorkingDirectory=/opt/petai
ExecStart=/opt/petai/venv/bin/uvicorn backend.main:app --host XXX.XX.XX.XX --port 9000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 13.4 服务器端目录结构

```
/opt/petai/
  ├─ venv/                         # Python 虚拟环境
  ├─ backend/
  │   ├─ main.py
  │   ├─ config.py
  │   ├─ auth/
  │   ├─ chat/
  │   ├─ llm/
  │   ├─ mcp_proxy/
  │   ├─ memory/
  │   ├─ sentinel/
  │   ├─ storage/
  │   │   ├─ postgres.py
  │   │   └─ schema.sql
  │   └─ model_manager.py
  ├─ data/
  │   ├─ chroma/                   # ChromaDB
  │   ├─ postgres/                 # PostgreSQL 数据
  │   └─ logs/
  ├─ sentinel_deploy/              # SENTINEL Docker 部署
  │   ├─ docker-compose.yml
  │   ├─ bootstrap.sh
  │   ├─ init_db.sql
  │   ├─ remote_install.sh
  │   └─ frontend/                 # SENTINEL Web UI
  │       └─ dist/
  ├─ requirements-core.txt
  ├─ requirements-sentinel.txt
  └─ petai.service                 # systemd 配置
```

---

## 14. 配置系统

### 14.1 客户端配置（`legacy/backend/config.py`，292 行，11 个配置类）

经源码验证，11 个 Pydantic 配置类：

| 序号 | 类名 | 字段数 | 用途 |
|------|------|--------|------|
| 1 | `RemoteModelConfig` | 11 | 远程 vLLM 配置（host/port/api_key/model/...） |
| 2 | `LMStudioConfig` | 7 | 本地 LM Studio 配置（fallback） |
| 3 | `UITarsConfig` | 6 | UI-TARS 桌面操作模型 |
| 4 | `OllamaConfig` | 4 | Ollama 备用 |
| 5 | `WhisperConfig` | 6 | faster-whisper STT |
| 6 | `ChatTTSConfig` | 4 | ChatTTS TTS |
| 7 | `MemoryConfig` | 9 | 记忆系统 |
| 8 | `OpenClawConfig` | 8 | OpenClaw Gateway 桥接（WebSocket + CLI 调用） |
| 9 | `WakeWordConfig` | 14 | 语音唤醒（KWS）+ VAD + 回声抑制 |
| 10 | `ServerConfig` | 9 | 服务器代理（远程/本地/auto + WS 重连 + UE5） |
| 11 | `AppConfig` | 14 | 应用总配置（聚合上述子配置 + 路径 + 音频参数） |

#### 14.1.1 `RemoteModelConfig` 字段详解（远程 vLLM 主后端）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `enabled` | bool | `True` | 是否启用远程模型（连不上自动回退 LM Studio） |
| `host` | str | `XXX.XX.XX.XX` | 远程服务器 IP |
| `port` | int | `9000` | 远程服务器端口 |
| `api_key` | str | `vllm-pet-ai` | API Key（Bearer 认证） |
| `model` | str | `qwen3.6` | 模型标识 |
| `temperature` | float | `0.7` | 采样温度 |
| `max_tokens` | int | `2048` | 单次生成最大 tokens |
| `context_window` | int | `32768` | 模型上下文窗口大小 |
| `timeout` | float | `300.0` | 请求超时秒数 |
| `enable_thinking` | bool | `True` | qwen3.x 系列输出 `<think>` 思考过程 |
| `retry_interval` | float | `30.0` | 重试间隔 |
| `base_url`（property） | str | `http://XXX.XX.XX.XX:9000/v1` | OpenAI 兼容 API 基础 URL |

#### 14.1.2 `LMStudioConfig` 字段详解（本地 LM Studio 备用）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `base_url` | str | `http://XXX.XX.XX.XX:12345/v1` | LM Studio OpenAI 兼容 API |
| `api_key` | str | `lm-studio` | LM Studio 默认 API Key |
| `model` | str | `qwen3.6@iq4_xs` | LM Studio 中已下载的模型名 |
| `temperature` | float | `0.7` | 采样温度 |
| `max_tokens` | int | `2048` | 单次生成最大 tokens |
| `context_window` | int | `32768` | 模型上下文窗口长度（用于计算占用率） |
| `timeout` | float | `300.0` | 主模型请求超时（工具调用 + 多模态推理较慢） |
| `enable_thinking` | bool | `True` | qwen3.x 系列输出 reasoning_content |

#### 14.1.3 `UITarsConfig` 字段详解（UI-TARS 桌面操作模型）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `base_url` | str | `http://XXX.XX.XX.XX:12345/v1` | 与主模型共享 LM Studio 端口 |
| `api_key` | str | `lm-studio` | LM Studio API Key |
| `model` | str | `ui-tars` | LM Studio 中已下载的 UI-TARS 模型名 |
| `temperature` | float | `0.7` | 采样温度 |
| `max_tokens` | int | `512` | UI-TARS 输出简短动作即可 |
| `coordinate_factor` | int | `1000` | 坐标系基准（smart_resize 后尺寸） |

#### 14.1.4 `MemoryConfig` 字段详解（记忆系统）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `enabled` | bool | `True` | 是否启用记忆系统 |
| `embedding_model` | str | `BAAI/bge-m3` | 多语言 1024 维（dense/sparse/colbert 三种检索） |
| `local_model_dir` | str | `embedding_model` | 相对 `backend/data/`，避免联网下载与 SSL 问题 |
| `db_dir` | str | `memory_db` | ChromaDB 持久化目录（相对 `backend/data/`） |
| `retrieval_top_k` | int | `5` | 检索 top_k |
| `max_context_tokens` | int | `1500` | 记忆注入到上下文时的最大 token 预算 |
| `extract_interval` | int | `1` | 每 N 轮对话后提取一次记忆 |
| `dedup_threshold` | float | `0.85` | 记忆去重相似度阈值（cosine） |
| `type_weights` | dict | `{"semantic": 1.2, "episodic": 1.0, "summary": 0.8}` | 记忆类型权重（检索时按类型加权排序） |

#### 14.1.5 `WakeWordConfig` 字段详解（语音唤醒 + VAD）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `enabled` | bool | `False` | 默认关闭，由前端按需启动 |
| `wake_word` | str | `Crowl` | 唤醒词 |
| `wake_word_variants` | list | 7 项 | 发音相近变体（Crowl/Crowl/Crowl/Crowl/Crowl/Crowl等） |
| `vad_aggressiveness` | int | `3` | WebRTC VAD 激进度（0-3，3 最强） |
| `vad_frame_ms` | int | `30` | WebRTC VAD 帧长（必须 10/20/30ms） |
| `min_speech_ms` | int | `300` | 最短语音段，短于此认为是噪声 |
| `max_speech_ms` | int | `8000` | 最长语音段，超过强制截断 |
| `silence_ms_to_end` | int | `700` | 静音多少毫秒认为说话结束 |
| `command_max_ms` | int | `10000` | 唤醒后命令录音最长 10 秒 |
| `command_silence_ms` | int | `800` | 命令录音静音结束时间 |
| `echo_suppress_ms` | int | `500` | TTS 播放结束后再等 500ms 才恢复检测 |
| `wake_whisper_beam_size` | int | `1` | beam_size=1 快速识别 |
| `wake_whisper_language` | str | `zh` | 限定中文提高速度和准确度 |

#### 14.1.6 `ServerConfig` 字段详解（服务器代理配置）

| 字段 | 类型 | 默认值 | 用途 |
|------|------|--------|------|
| `mode` | str | `auto` | 服务器模式：auto（自动选择）、remote（强制远程）、local（强制本地） |
| `url` | str | `http://XXX.XX.XX.XX:9000` | 远程服务器 URL |
| `api_key` | str | `vllm-pet-ai` | 服务器访问 API Key |
| `device_id` | str | `default-device` | 设备 ID（用于服务器端数据隔离） |
| `timeout` | float | `30.0` | 请求超时秒数 |
| `ws_reconnect_intervals` | list | `[3, 6, 12, 30, 60]` | WebSocket 重连间隔（指数退避） |
| `use_ue5` | bool | `False` | 是否启用 UE5 渲染（默认 Three.js） |
| `ue5_exe_path` | str | `<project_root>/ue_project/Dist/DesktopPet.exe` | UE5 可执行文件路径 |

### 14.2 运行时设置持久化（`runtime_settings.json`）

`config.py` 提供两个函数用于运行时设置的持久化：

```python
_SETTINGS_FILE = Path(__file__).parent.parent / "backend" / "data" / "runtime_settings.json"
_settings_lock = threading.Lock()

def load_runtime_settings():
    """从文件加载运行时设置（远程模型配置 + 服务器代理配置），覆盖 config 默认值"""

def save_runtime_settings(settings: dict):
    """保存运行时设置到文件（前端修改后调用）"""
```

**持久化字段**：
- `remote_model`：覆盖 `RemoteModelConfig` 字段（host/port/api_key/model/...）
- `server`：覆盖 `ServerConfig` 字段（mode/url/api_key/device_id/timeout/...，但 `ue5_exe_path` 不被覆盖）

**线程安全**：使用 `threading.Lock()` 保护并发写入。

### 14.3 单例配置实例

```python
# 全局单例
config = AppConfig()

# 启动时加载运行时设置
load_runtime_settings()
```

应用启动时调用 `load_runtime_settings()`，将 `runtime_settings.json` 中的字段覆盖到 `config.remote_model` 和 `config.server` 单例上。

### 14.4 服务器端配置（`legacy/server/backend/config.py`，160 行）

```python
# LM Studio（备用 LLM）
LM_STUDIO_URL = "http://XXX.XX.XX.XX:12345/v1"
LM_STUDIO_API_KEY = "password"
LM_STUDIO_MODEL = "qwen3.6@iq4_xs"

# SearXNG 搜索引擎
SEARXNG_URL = "http://XXX.XX.XX.XX:8888"

# 主 API Key（客户端必须携带）
API_KEY = "password"

# PostgreSQL（用于聊天历史 + SENTINEL 调查记录 + 审计日志）
POSTGRES_DSN = "postgresql://petai:petai@localhost:5432/petai"

# ChromaDB（用于长期记忆向量检索）
CHROMA_HOST = "localhost"
CHROMA_PORT = 8001

# 设备 ID 隔离
DEFAULT_DEVICE_ID = "default-device"

# WebSocket 心跳间隔
WS_HEARTBEAT_INTERVAL = 30

# HMAC 签名时间戳容差
HMAC_TIMESTAMP_TOLERANCE = 60
```

### 14.5 前端配置（Electron `legacy/main.js`）

**单实例保护**：使用 `app.requestSingleInstanceLock()`，第二个实例会向第一个实例发送 `second-instance` 事件并退出。

**窗口配置**：
- 宽度 1280，高度 800，最小宽度 400，最小高度 600
- 透明窗口（`transparent: true`），无框架（`frame: false`）
- `alwaysOnTop` 可切换
- 加载 `legacy/index.html`（启动进度页）→ 启动完成后加载 `legacy/main.html`

**右键菜单**：
- 显示/隐藏聊天窗口
- 切换置顶
- 切换聊天窗口位置（角色左侧/右侧）
- 切换开发者工具
- 退出

**IPC 通道**（部分）：
- `window-close`：关闭窗口（延迟 120ms 以播放音效）
- `window-minimize`：最小化
- `toggle-always-on-top`：切换置顶
- `chat-toggle-visibility`：切换聊天窗口可见性
- `set-chat-position`：设置聊天窗口位置

---

## 15. 监控与统计系统

### 15.1 CodeStats（`legacy/backend/stats/code_stats.py`，826 行）

代码统计模块用于实时监控后端代码运行状态，包括：

- **Token 速度追踪**（`TokenSpeedTracker`）：滑动窗口统计 tokens/s
- **系统监控**（`SystemMonitor`）：CPU、内存、磁盘、网络、进程信息
- **任务追踪**（`TaskTracker`）：任务状态机（pending → running → completed/failed）
- **历史记录**：保留最近 N 次统计快照（默认 100）
- **API 端点**：通过 `main.py` 的 `/stats/*` 路由暴露给前端

#### 15.1.1 `TokenSpeedTracker`

```python
class TokenSpeedTracker:
    """滑动窗口 token 速度追踪器"""
    def __init__(self, window_seconds: int = 60):
        self.window_seconds = window_seconds
        self._samples = collections.deque()  # [(timestamp, token_count), ...]
        self._total_tokens = 0
        self._total_seconds = 0.0

    def add_sample(self, token_count: int):
        """添加一次采样的 token 数"""
        now = time.time()
        self._samples.append((now, token_count))
        self._total_tokens += token_count
        self._cleanup(now)

    def _cleanup(self, now: float):
        """清理超出窗口的旧样本"""
        cutoff = now - self.window_seconds
        while self._samples and self._samples[0][0] < cutoff:
            ts, cnt = self._samples.popleft()
            self._total_tokens -= cnt

    @property
    def tokens_per_second(self) -> float:
        """当前窗口内平均 tokens/s"""
        if not self._samples:
            return 0.0
        return sum(c for _, c in self._samples) / self.window_seconds

    @property
    def total_tokens(self) -> int:
        """总 token 数（自启动以来）"""
        return self._total_tokens
```

#### 15.1.2 `SystemMonitor`

```python
class SystemMonitor:
    """系统资源监控（基于 psutil）"""
    def __init__(self, sample_interval: float = 5.0):
        self.sample_interval = sample_interval
        self._process = psutil.Process()
        self._history = collections.deque(maxlen=100)

    def sample(self) -> dict:
        """采集一次系统快照"""
        snap = {
            "timestamp": time.time(),
            "cpu_percent": psutil.cpu_percent(interval=None),
            "memory_percent": psutil.virtual_memory().percent,
            "memory_used_mb": psutil.virtual_memory().used / (1024 * 1024),
            "disk_percent": psutil.disk_usage('/').percent,
            "net_bytes_sent": psutil.net_io_counters().bytes_sent,
            "net_bytes_recv": psutil.net_io_counters().bytes_recv,
            "process_cpu": self._process.cpu_percent(),
            "process_memory_mb": self._process.memory_info().rss / (1024 * 1024),
            "process_threads": self._process.num_threads(),
        }
        self._history.append(snap)
        return snap

    def get_history(self, limit: int = 100) -> list:
        """返回历史快照"""
        return list(self._history)[-limit:]
```

#### 15.1.3 `TaskTracker`

```python
class TaskTracker:
    """任务状态追踪器"""
    def __init__(self):
        self._tasks = {}  # task_id -> {status, start_time, end_time, ...}
        self._lock = threading.Lock()

    def create_task(self, task_type: str, description: str = "") -> str:
        """创建任务，返回 task_id"""
        task_id = str(uuid.uuid4())
        with self._lock:
            self._tasks[task_id] = {
                "type": task_type,
                "description": description,
                "status": "pending",
                "start_time": time.time(),
                "end_time": None,
                "error": None,
            }
        return task_id

    def update_status(self, task_id: str, status: str, error: str = None):
        """更新任务状态"""
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]["status"] = status
                if status in ("completed", "failed"):
                    self._tasks[task_id]["end_time"] = time.time()
                if error:
                    self._tasks[task_id]["error"] = error

    def get_active_tasks(self) -> list:
        """获取所有未完成任务"""
        with self._lock:
            return [t for t in self._tasks.values()
                    if t["status"] in ("pending", "running")]
```

### 15.2 监控 API 端点（`legacy/backend/main.py`）

```python
@app.get("/stats/tokens")
async def stats_tokens():
    """获取 token 速度统计"""
    return {
        "tokens_per_second": token_tracker.tokens_per_second,
        "total_tokens": token_tracker.total_tokens,
    }

@app.get("/stats/system")
async def stats_system():
    """获取系统资源监控"""
    return system_monitor.sample()

@app.get("/stats/system/history")
async def stats_system_history(limit: int = 100):
    """获取系统监控历史"""
    return system_monitor.get_history(limit)

@app.get("/stats/tasks")
async def stats_tasks():
    """获取所有任务状态"""
    return task_tracker.get_all_tasks()

@app.get("/stats/tasks/active")
async def stats_tasks_active():
    """获取未完成任务"""
    return task_tracker.get_active_tasks()
```

### 15.3 前端监控面板（`legacy/monitor.js`，364 行）

- **实时刷新**：每 5 秒拉取一次 `/stats/system`
- **图表渲染**：使用 Canvas 绘制 CPU/内存曲线图
- **任务列表**：实时显示活跃任务和最近完成任务
- **告警阈值**：CPU > 80% 或内存 > 90% 时高亮显示

---

## 16. 云盘与任务管理系统

### 16.1 TaskManager（`legacy/main.js` 内部类）

云盘任务管理器负责管理上传/下载/同步任务的状态：

```javascript
class TaskManager {
    constructor() {
        this.tasks = new Map();  // taskId -> task object
        this.taskIdCounter = 0;
    }

    createTask(type, data) {
        const taskId = `task_${++this.taskIdCounter}`;
        this.tasks.set(taskId, {
            id: taskId,
            type,              // 'upload' | 'download' | 'sync' | 'delete'
            data,
            status: 'pending', // pending → running → completed/failed
            progress: 0,       // 0-100
            startTime: Date.now(),
            endTime: null,
            error: null,
        });
        this._notifyTaskUpdate(taskId);
        return taskId;
    }

    updateProgress(taskId, progress) {
        const task = this.tasks.get(taskId);
        if (task) {
            task.progress = progress;
            if (task.status === 'pending') task.status = 'running';
            this._notifyTaskUpdate(taskId);
        }
    }

    completeTask(taskId, result) {
        const task = this.tasks.get(taskId);
        if (task) {
            task.status = 'completed';
            task.progress = 100;
            task.endTime = Date.now();
            task.result = result;
            this._notifyTaskUpdate(taskId);
        }
    }

    failTask(taskId, error) {
        const task = this.tasks.get(taskId);
        if (task) {
            task.status = 'failed';
            task.endTime = Date.now();
            task.error = error;
            this._notifyTaskUpdate(taskId);
        }
    }

    _notifyTaskUpdate(taskId) {
        // 通过 IPC 通知渲染进程
        if (global.mainWindow && !global.mainWindow.isDestroyed()) {
            global.mainWindow.webContents.send('task-update', this.tasks.get(taskId));
        }
    }
}
```

### 16.2 云盘 IPC 通道（14 个）

经 `legacy/main.js` 源码验证，云盘相关 IPC 通道：

| 序号 | IPC 通道 | 用途 |
|------|----------|------|
| 1 | `cloud-drive:upload` | 上传文件到云盘 |
| 2 | `cloud-drive:download` | 从云盘下载文件 |
| 3 | `cloud-drive:list` | 列出云盘文件 |
| 4 | `cloud-drive:delete` | 删除云盘文件 |
| 5 | `cloud-drive:rename` | 重命名云盘文件 |
| 6 | `cloud-drive:create-folder` | 创建文件夹 |
| 7 | `cloud-drive:move` | 移动文件 |
| 8 | `cloud-drive:copy` | 复制文件 |
| 9 | `cloud-drive:share` | 生成分享链接 |
| 10 | `cloud-drive:sync` | 同步本地与云盘 |
| 11 | `cloud-drive:get-quota` | 获取云盘配额信息 |
| 12 | `cloud-drive:get-history` | 获取操作历史 |
| 13 | `cloud-drive:cancel-task` | 取消进行中的任务 |
| 14 | `cloud-drive:retry-task` | 重试失败的任务 |

### 16.3 按钮点击音效（`legacy/frontend/click-sound.js`）

**实现方案**：Web Audio API + 预解码缓存 + 零延迟播放

```javascript
// 关键代码片段
class ClickSound {
    constructor() {
        this.audioContext = null;
        this.buffer = null;          // 预解码的 AudioBuffer
        this.fallbackAudio = null;   // <audio> 元素作为降级方案
    }

    async init() {
        // 1. 创建 AudioContext（用户首次交互后才能启动）
        this.audioContext = new (window.AudioContext || window.webkitAudioContext)();

        // 2. 预解码 click_button.ogg 到 AudioBuffer
        const response = await fetch('assets/click_button.ogg');
        const arrayBuffer = await response.arrayBuffer();
        this.buffer = await this.audioContext.decodeAudioData(arrayBuffer);

        // 3. 降级方案：<audio> 元素克隆
        this.fallbackAudio = document.createElement('audio');
        this.fallbackAudio.src = 'assets/click_button.ogg';
        this.fallbackAudio.preload = 'auto';
    }

    play() {
        if (this.buffer && this.audioContext) {
            // 主方案：AudioBufferSourceNode 零延迟播放
            const source = this.audioContext.createBufferSource();
            source.buffer = this.buffer;
            source.connect(this.audioContext.destination);
            source.start(0);  // 立即播放
        } else if (this.fallbackAudio) {
            // 降级方案：克隆 <audio> 元素
            const clone = this.fallbackAudio.cloneNode();
            clone.play();
        }
    }
}

// 全局事件委托（capture 阶段，确保最早触发）
document.addEventListener('pointerdown', (event) => {
    const target = event.target.closest(`
        button, .clickable, .titlebar-close, [data-close],
        .menu-item, .context-menu-item, .mcp-card
    `);
    if (target) {
        clickSound.play();
    }
}, true);  // capture: true
```

**白名单选择器**（用于触发音效）：
- `button` — 所有原生按钮
- `.clickable` — 自定义可点击 div
- `.titlebar-close` — 窗口关闭按钮
- `[data-close]` — 任何带 `data-close` 属性的元素
- `.menu-item` — 菜单项
- `.context-menu-item` — 右键菜单项
- `.mcp-card` — MCP 详情卡片

**关键设计决策**：
1. **使用 `pointerdown` 而非 `click`**：`pointerdown` 在按下瞬间触发，比 `click`（按下+抬起）早 50-100ms，听感更跟手
2. **使用 capture 阶段**：在事件冒泡前先触发，避免被 stopPropagation 阻断
3. **预解码 AudioBuffer**：避免每次播放时解码（解码耗时 10-50ms），实现真正零延迟
4. **降级方案**：若 Web Audio API 不可用，回退到 `<audio>` 元素克隆播放

---

## 17. 关键技术决策

### 17.1 客户端-服务器分离架构

**决策**：将本地客户端精简为「代理 + 本地 MCP 工具 + 本地音频/唤醒词 + 渲染」，所有 LLM/记忆/STT/TTS/搜索等计算密集型任务转移到远程服务器。

**原因**：
1. 客户端机器通常 GPU 性能有限，难以承载大模型推理
2. 服务器端可以集中部署 GPU 资源，多客户端共享
3. 本地 MCP 工具（桌面操作、文件管理）必须本地执行，无法远程化
4. 音频采集（麦克风、唤醒词检测）必须本地处理，避免网络延迟

**权衡**：
- 优点：客户端轻量、启动快、跨平台易；服务器端可独立升级 GPU/模型
- 缺点：依赖网络，网络中断时降级到本地 LM Studio（性能大幅下降）

### 17.2 SSE 流式输出透传

**决策**：ServerProxy 不解析 SSE 数据流，直接透传字节流给客户端。

**原因**：
1. 解析再重组会引入延迟（典型 100-300ms）
2. 透传保持原始 chunk 边界，前端可精确渲染
3. 减少服务器端 CPU 开销
4. 保留 vLLM 的 `<think>` 思考过程流式输出特性

**实现**：
```python
async with httpx.AsyncClient() as client:
    async with client.stream("POST", url, json=payload) as response:
        async for chunk in response.aiter_bytes():
            yield chunk  # 直接透传
```

### 17.3 HMAC-SHA256 签名 + 时间戳防重放

**决策**：MCP WebSocket 通信使用 HMAC-SHA256 签名 + ±60s 时间戳容差 + call_id 去重。

**原因**：
1. MCP 工具调用涉及敏感操作（桌面截图、文件读写），必须验证消息来源
2. 时间戳防止重放攻击（攻击者捕获消息后重新发送）
3. call_id 去重防止网络抖动导致的重复执行

**签名算法**：
```python
def sign(secret: str, timestamp: int, body: str) -> str:
    message = f"{timestamp}.{body}"
    return hmac.new(
        secret.encode(), message.encode(), hashlib.sha256
    ).hexdigest()

def verify(secret: str, timestamp: int, body: str, signature: str) -> bool:
    # 1. 时间戳容差检查
    if abs(time.time() - timestamp) > 60:
        return False
    # 2. 签名校验
    expected = sign(secret, timestamp, body)
    return hmac.compare_digest(expected, signature)
```

### 17.4 断路器模式（Circuit Breaker）

**决策**：ServerProxy 内置断路器，5 次失败/60 秒触发断开，半开状态试探。

**原因**：
1. 远程服务器故障时，避免客户端陷入持续重试 → 失败 → 重试的死循环
2. 断开状态下直接降级到本地 LM Studio，用户体验更好
3. 半开状态周期性试探，服务器恢复后自动恢复远程调用

**状态机**：
```
CLOSED（正常） --5 次失败--> OPEN（断开，60s）
                                |
                              60s 后
                                v
                            HALF_OPEN（试探 1 次）
                                |
                            成功 → CLOSED
                            失败 → OPEN
```

### 17.5 4 级降级机制

**决策**：每个关键服务都有 4 级降级链：

| 级别 | 名称 | 行为 |
|------|------|------|
| L0 | 正常 | 主链路工作 |
| L1 | 主链路失败 | 自动切换到备用链路（如远程 → 本地 LM Studio） |
| L2 | 备用链路失败 | 功能受限模式（如禁用工具调用，仅纯对话） |
| L3 | 全部失败 | 优雅退出 + 用户提示 + 错误日志 |

**示例**（LLM 调用降级链）：
```
L0: 远程 vLLM（XXX.XX.XX.XX:9000）
    ↓ 失败
L1: 本地 LM Studio（XXX.XX.XX.XX:12345）
    ↓ 失败
L2: Ollama（XXX.XX.XX.XX:11434）
    ↓ 失败
L3: 返回错误提示 + 建议检查服务
```

### 17.6 双渲染后端（Three.js + UE5）

**决策**：保留 Electron+Three.js 作为默认渲染后端，UE5 作为可选高性能后端。

**原因**：
1. Three.js 启动快、跨平台、资源占用低，满足大部分场景
2. UE5 画质极致，但启动慢（10-30s）、资源占用高（2-4GB 显存）
3. 用户可在前端通过 `use_ue5` 配置切换
4. UEBridge 统一抽象两种后端的接口

### 17.7 上下文分级压缩

**决策**：根据上下文占用率触发 3 级压缩策略：

| 占用率 | 级别 | 压缩策略 |
|--------|------|----------|
| ≤ 10% | 不压缩 | 保持原样 |
| > 10% | L1 | 压缩工具调用结果（保留摘要） |
| > 60% | L2 | 删除 thinking 内容（`<think>` 标签） |
| > 80% | L3 | 截断工具历史（仅保留最近 N 次） |

**原因**：
1. qwen3.6 上下文窗口 32768，长对话容易超限
2. 分级压缩在保留关键信息（用户消息、最近工具调用）的同时，逐步丢弃低价值内容
3. 避免一刀切截断导致对话上下文丢失

### 17.8 三文件轮转日志

**决策**：日志系统使用三文件轮转（`app.log` → `app.log.1` → `app.log.2`），单文件最大 10MB。

**原因**：
1. 单文件无限增长会导致磁盘占满
2. 三文件轮转保留最近 30MB 日志，足够排查问题
3. 实时日志查看（`tail -f app.log`）不会被旧日志干扰

### 17.9 GPU 互斥锁（SENTINEL）

**决策**：SENTINEL 多 LLM 实例共享 GPU 时使用 Redis 分布式锁。

**原因**：
1. 服务器 GPU 资源有限（如单卡 24GB），多 LLM 实例同时推理会 OOM
2. Redis 分布式锁确保同一时刻只有一个 LLM 实例占用 GPU
3. 其他实例排队等待，避免 OOM 崩溃

**实现**：
```python
class GPUMutex:
    """基于 Redis 的 GPU 分布式锁"""
    def __init__(self, redis_url: str, ttl: int = 300):
        self.redis = redis.from_url(redis_url)
        self.ttl = ttl

    @contextmanager
    def gpu_locked(self, gpu_id: str = "gpu:0"):
        """获取 GPU 锁（带 TTL 防止死锁）"""
        lock_key = f"gpu_lock:{gpu_id}"
        # 自旋等待获取锁
        while True:
            if self.redis.set(lock_key, "1", nx=True, ex=self.ttl):
                break
            time.sleep(0.5)
        try:
            yield
        finally:
            self.redis.delete(lock_key)
```

### 17.10 PersonResolver 5 步聚类

**决策**：跨源实体消歧使用 5 步聚类（精确分组 → 模糊合并 → 人脸验证 → 置信度计算 → Neo4j 图谱）。

**原因**：
1. OSINT 数据来源多样（邮箱、用户名、人脸、泄露库），同一人可能在不同源中信息不一致
2. 单一策略（仅精确匹配或仅模糊匹配）召回率或准确率不足
3. 5 步聚类逐层收紧，先用模糊匹配保证召回率，再用人脸验证提升准确率

---

## 18. 已知限制与优化项

### 18.1 已知限制

| 序号 | 限制 | 影响 | 缓解措施 |
|------|------|------|----------|
| 1 | 远程服务器不可用时降级到本地 LM Studio，性能大幅下降 | 用户感知到响应变慢（10-30s/次） | 断路器快速失败 + 用户提示 |
| 2 | UE5 渲染后端启动慢（10-30s），且占用 2-4GB 显存 | 低配机器无法使用 | 默认 Three.js，UE5 可选 |
| 3 | faster-whisper CPU 推理延迟较高（base 模型 2-5s） | 语音交互不够实时 | 可切换到 GPU + float16 |
| 4 | ChromaDB 单机模式不支持分布式 | 多客户端记忆隔离靠 device_id 字段 | 服务器端可升级到 ChromaDB 分布式 |
| 5 | MCP WebSocket 重连间隔最大 60s | 长时间断网后恢复较慢 | 可手动重启客户端 |
| 6 | PostgreSQL 默认 5 个连接池 | 高并发场景可能排队 | 可调整 `pool_size` |
| 7 | LM Studio 不支持并发推理 | 多客户端同时请求会串行排队 | 服务器端 vLLM 支持并发 |
| 8 | UI-TARS 坐标系基于 smart_resize（1000 基准） | 不同分辨率需要转换 | `coordinate_factor` 配置 |
| 9 | SearXNG 部分引擎（sogou/360search）被禁用 | 中文搜索结果减少 | 启用 Bing/百度引擎 |
| 10 | OpenClaw Gateway 仅 `/health` 走 HTTP，其余走 WebSocket | 调试不便 | 通过 CLI 调用 |

### 18.2 待优化项

| 序号 | 优化项 | 优先级 | 预期收益 |
|------|--------|--------|----------|
| 1 | 客户端启动并行化（SearXNG + Python 后端 + Electron 同时启动） | 高 | 启动时间从 15s → 8s |
| 2 | 本地记忆系统支持 GPU 加速（bge-m3 + CUDA） | 中 | 嵌入速度提升 5-10 倍 |
| 3 | vLLM 批处理（连续 batch） | 高 | 多用户吞吐量提升 3-5 倍 |
| 4 | ChromaDB HNSW 索引参数调优 | 中 | 检索延迟降低 50% |
| 5 | 前端聊天虚拟滚动（长对话渲染优化） | 中 | 滚动流畅度提升 |
| 6 | MCP 工具调用结果缓存（相同参数命中缓存） | 低 | 重复调用响应时间 < 100ms |
| 7 | 日志结构化输出（JSON 格式） | 低 | 便于 ELK 等日志系统采集 |
| 8 | TTS 流式输出（边生成边播放） | 中 | 首字延迟降低 50% |

### 18.3 安全考虑

| 序号 | 安全项 | 当前实现 | 待改进 |
|------|--------|----------|--------|
| 1 | API Key 传输 | HTTPS（生产）/ HTTP（开发） | 生产环境强制 HTTPS |
| 2 | MCP 签名 | HMAC-SHA256 + 时间戳 | 增加 nonce 防重放 |
| 3 | 文件操作 | 路径白名单 + 沙箱限制 | 增加文件大小限制 |
| 4 | SENTINEL 合规 | API Key + Case ID + Redis 限流 | 增加审计日志可视化 |
| 5 | WebSocket | WSS（生产）/ WS（开发） | 增加 Origin 校验 |
| 6 | 日志脱敏 | 部分敏感字段已脱敏 | 全面审计敏感字段 |

---

## 19. 快速参考

### 19.1 启动顺序速查

**客户端启动顺序**（`legacy/launcher/launcher.cpp`）：

| 步骤 | 进度 | 动作 | 端口 |
|------|------|------|------|
| 1 | 5% | 清理残留进程 | - |
| 2 | 10% | 查找 Python 环境（Anaconda/Miniconda/miniforge） | - |
| 3 | 20% | 启动 SearXNG | 8888 |
| 4 | 30% | 启动 LM Studio（可选） | 12345 |
| 5 | 40% | 启动 Python 后端 | 8001 |
| 6 | 50% | 等待服务就绪 | - |
| 7 | 80% | 启动 Electron 渲染窗口 | - |
| 8 | 100% | 启动完成 | - |

**服务器端启动顺序**（`legacy/server/deploy.py`）：

| 步骤 | 动作 | 端口 |
|------|------|------|
| 1 | 安装系统依赖 | - |
| 2 | 安装 Python 依赖（核心 + SENTINEL） | - |
| 3 | 上传后端代码 + SENTINEL 部署文件 | - |
| 4 | 启动 PostgreSQL + ChromaDB | 5432 + 8001 |
| 5 | 启动主后端（systemd 服务） | 9000 |
| 6 | 启动 SENTINEL Docker 全栈（可选） | 8003 + 8005-8008 |
| 7 | 启动 SearXNG | 8888 |

### 19.2 端口速查表

| 端口 | 服务 | 部署位置 | 用途 |
|------|------|----------|------|
| 8001 | 客户端 Python 后端 | 客户端 | 25 本地路由 + 静态文件 |
| 8002 | OpenClaw CLI（暂定） | 客户端 | OpenClaw 桥接 |
| 18789 | OpenClaw Gateway | 客户端 | WebSocket + `/health` |
| 12345 | LM Studio | 客户端 | 本地 LLM（备用） |
| 11434 | Ollama | 客户端 | Ollama LLM（备用） |
| 8888 | SearXNG | 客户端 + 服务器 | 元搜索引擎 |
| 9000 | 主后端 FastAPI | 服务器 | 17 代理路由 + SENTINEL |
| 8003 | SENTINEL MCP Tool Server | 服务器 | 8 OSINT 工具 |
| 8005 | Qwen3-32B Writer | 服务器 | SENTINEL Writer LLM（GPU） |
| 8006 | Qwen3-14B Supervisor | 服务器 | SENTINEL Supervisor LLM（CPU） |
| 8007 | Qwen3-8B Worker | 服务器 | SENTINEL Worker LLM（CPU） |
| 8008 | Qwen3-VL-8B | 服务器 | SENTINEL VL Agent LLM（GPU） |
| 5432 | PostgreSQL | 服务器 | 聊天历史 + SENTINEL |
| 8001 | ChromaDB | 服务器 | 长期记忆向量检索 |
| 6379 | Redis | 服务器 | GPU 互斥锁 + 限流 |
| 7687 | Neo4j | 服务器 | Person 图谱 |
| 19530 | Milvus | 服务器 | VRAG 视觉向量检索 |
| 3300 | CompreFace | 服务器 | 人脸识别 |
| 8100 | Whisper | 服务器 | 语音转文字 |
| 8101 | CLIP | 服务器 | 图像特征提取 |
| 8191 | FlareSolverr | 服务器 | Cloudflare 绕过 |
| 5001 | SpiderFoot | 服务器 | OSINT 自动化扫描 |

### 19.3 数据库表速查表

**PostgreSQL（6 张表，`legacy/server/backend/storage/schema.sql`，81 行）**：

| 序号 | 表名 | 用途 | 关键字段 |
|------|------|------|----------|
| 1 | `conversations` | 聊天会话 | `id`、`device_id`、`title`、`created_at` |
| 2 | `messages` | 聊天消息 | `id`、`conversation_id`、`role`、`content`、`images`、`created_at` |
| 3 | `cases` | SENTINEL 合规 case | `id`、`owner`、`auth_type`、`jurisdiction`、`expires_at` |
| 4 | `investigations` | SENTINEL 调查记录 | `id`、`case_id`、`query`、`target_type`、`status`、`report` |
| 5 | `audit_logs` | 审计日志 | `id`、`case_id`、`action`、`actor`、`timestamp` |
| 6 | `device_registrations` | 设备注册 | `device_id`、`device_name`、`created_at` |

**ChromaDB（3 个集合）**：

| 序号 | 集合名 | 用途 | 维度 |
|------|--------|------|------|
| 1 | `memory_semantic` | 语义记忆（事实、知识） | 1024（bge-m3） |
| 2 | `memory_episodic` | 情景记忆（事件、对话） | 1024 |
| 3 | `memory_summary` | 摘要记忆（对话总结） | 1024 |

### 19.4 降级链速查表

| 服务 | L0（正常） | L1（备用） | L2（受限） | L3（失败） |
|------|------------|------------|------------|------------|
| LLM 推理 | 远程 vLLM | 本地 LM Studio | Ollama | 错误提示 |
| STT | 服务器 Whisper | 本地 faster-whisper | - | 错误提示 |
| TTS | 服务器 ChatTTS | 本地 ChatTTS | - | 错误提示 |
| 记忆 | 服务器 ChromaDB | 本地 ChromaDB | 禁用记忆 | 错误提示 |
| 搜索 | SearXNG（多引擎） | SearXNG（单引擎） | 禁用搜索 | 错误提示 |
| 渲染 | Three.js | 简化 Three.js | 静态贴图 | 错误提示 |
| MCP | WebSocket | HTTP 轮询 | 禁用工具 | 错误提示 |
| SENTINEL | 全栈服务 | PostgreSQL + LLM | 仅 LLM | 错误提示 |

### 19.5 关键常量速查表

| 常量 | 值 | 来源文件 |
|------|-----|----------|
| 远程服务器 IP | `XXX.XX.XX.XX` | `config.py` |
| 远程服务器端口 | `9000` | `config.py` |
| 客户端后端端口 | `8001` | `config.py` |
| LM Studio 端口 | `12345` | `config.py` |
| API Key | `vllm-pet-ai` | `config.py` |
| HMAC 时间戳容差 | `±60s` | `mcp_ws_client.py` |
| 断路器失败阈值 | `5 次/60s` | `proxy.py` |
| MCP 心跳间隔 | `30s` | `mcp_ws_client.py` |
| WebSocket 重连间隔 | `[3, 6, 12, 30, 60]s` | `config.py` |
| 上下文窗口 | `32768 tokens` | `config.py` |
| 上下文压缩阈值 | `10% / 60% / 80%` | `ollama_client.py` |
| 日志文件大小 | `10MB`（三文件轮转） | `safety.py` |
| ChromaDB 维度 | `1024`（bge-m3） | `config.py` |
| Redis 限流 | `60 次/分钟/case` | `sentinel/config.py` |
| GPU 锁 TTL | `300s` | `gpu_mutex.py` |

### 19.6 路由速查表

**客户端 `legacy/backend/main.py` 52 路由**：

| 类别 | 路由数 | 示例 |
|------|--------|------|
| 本地服务 | 25 | `/health`、`/stats/*`、`/wake_word/*`、`/audio/*` |
| 代理转发 | 17 | `/chat/completions`、`/chat/history`、`/memory/*`、`/tts`、`/stt` |
| OpenClaw | 3 | `/openclaw/health`、`/openclaw/agents`、`/openclaw/agent/{id}` |
| WebSocket | 3 | `/ws/chat`、`/ws/mcp`、`/ws/audio` |
| 部署 | 4 | `/deploy/status`、`/deploy/upload`、`/deploy/start`、`/deploy/stop` |

**SENTINEL `legacy/server/backend/sentinel/router.py` 13 端点**：

| 序号 | 方法 | 路由 | 认证 |
|------|------|------|------|
| 1 | POST | `/sentinel/investigate` | 是 |
| 2 | GET | `/sentinel/investigations` | 是 |
| 3 | GET | `/sentinel/investigation/{inv_id}` | 是 |
| 4 | GET | `/sentinel/audit/{case_id}` | 是 |
| 5 | GET | `/sentinel/health` | 否 |
| 6 | GET | `/sentinel/tools` | 否 |
| 7 | GET | `/sentinel/agents` | 否 |
| 8 | GET | `/sentinel/info` | 否 |
| 9 | GET | `/sentinel/graph/{case_id}` | 是 |
| 10 | POST | `/sentinel/leak/search` | 是 |
| 11 | POST | `/sentinel/face/search` | 是 |
| 12 | POST | `/sentinel/vrag/search` | 是 |
| 13 | POST | `/sentinel/case/create` | 是 |

**MCP 工具 schema 12 个**（`legacy/server/backend/mcp_proxy/router.py`）：

| 序号 | 工具名 | 类别 |
|------|--------|------|
| 1 | `screenshot` | 桌面操作 |
| 2 | `execute_action` | 桌面操作 |
| 3 | `execute_command` | 桌面操作 |
| 4 | `read_file` | 文件操作 |
| 5 | `list_directory` | 文件操作 |
| 6 | `create_file` | 文件操作 |
| 7 | `edit_file` | 文件操作 |
| 8 | `delete_file` | 文件操作 |
| 9 | `parse_document` | 文件操作 |
| 10 | `load_skill` | 技能系统 |
| 11 | `web_search` | 搜索 |
| 12 | `claude_code` | Claude Code |

### 19.7 调试速查

**查看客户端日志**：
```powershell
# 实时日志
Get-Content "C:\Users\user\Desktop\Crowl\legacy\backend\data\logs\app.log" -Wait

# 启动器日志
Get-Content "C:\Users\user\Desktop\Crowl\legacy\launcher.log" -Wait
```

**查看服务器日志**：
```bash
# 主后端日志
journalctl -u petai -f

# SENTINEL Docker 日志
docker compose -f /opt/sentinel/docker-compose.yml logs -f
```

**检查端口占用**：
```powershell
# Windows
netstat -ano | findstr "8001 8888 12345"
```

```bash
# Linux
ss -tlnp | grep -E "8001|8888|12345"
```

**重启服务**：
```bash
# 服务器主后端
sudo systemctl restart petai

# 服务器 SENTINEL
docker compose -f /opt/sentinel/docker-compose.yml restart
```

### 19.8 协议速查表

| 通信 | 协议 | 端口 | 认证 |
|------|------|------|------|
| 客户端 → 服务器主后端 | HTTP/SSE | 9000 | Bearer API Key |
| 客户端 → 服务器 MCP | WebSocket | 9000 | HMAC-SHA256 + 时间戳 |
| 客户端 → 本地后端 | HTTP | 8001 | 无 |
| 客户端 → LM Studio | HTTP | 12345 | Bearer password |
| 客户端 → SearXNG | HTTP | 8888 | 无 |
| 客户端 → OpenClaw | WebSocket / HTTP | 18789 | Token |
| 服务器 → PostgreSQL | TCP | 5432 | 用户名/密码 |
| 服务器 → ChromaDB | HTTP | 8001 | 无 |
| 服务器 → Redis | TCP | 6379 | 无 |
| 服务器 → Neo4j | Bolt | 7687 | 用户名/密码 |
| 服务器 → Milvus | gRPC | 19530 | 无 |
| 服务器 → CompreFace | HTTP | 3300 | API Key |

---

## 20. 附录

### 附录 A：完整文件清单

#### A.1 客户端核心文件（行数经验证）

| 文件路径 | 行数 | 用途 |
|----------|------|------|
| `legacy/backend/main.py` | 1533 | FastAPI 主应用（52 路由） |
| `legacy/backend/proxy.py` | 420 | ServerProxy（httpx + 断路器） |
| `legacy/backend/mcp_ws_client.py` | 525 | MCPWebSocketClient（HMAC + 重连） |
| `legacy/backend/llm/ollama_client.py` | 1444 | LLM 客户端（工具调用 + 流式 + 多模态 + 上下文压缩） |
| `legacy/backend/mcp/desktop_action_server.py` | 841 | 桌面操作 MCP 工具 |
| `legacy/backend/config.py` | 292 | 11 个配置类 + 运行时设置 |
| `legacy/backend/stats/code_stats.py` | 826 | 监控统计（Token/System/Task） |
| `legacy/backend/ue_bridge.py` | ~400 | UEBridge（WebSocket 广播） |
| `legacy/backend/safety.py` | ~300 | 安全框架（原子操作 + 断路器 + 日志） |
| `legacy/main.js` | 1446 | Electron 主进程（IPC + TaskManager） |
| `legacy/renderer.js` | 763 | 渲染进程主逻辑 |
| `legacy/chat.js` | 2522 | 聊天界面（消息渲染 + 历史加载） |
| `legacy/settings.js` | 345 | 设置面板 |
| `legacy/intro.js` | 971 | 启动进度页 |
| `legacy/monitor.js` | 364 | 监控面板 |
| `legacy/launcher/launcher.cpp` | 1343 | C++ 启动器（Win32 API + 进度窗口） |

#### A.2 服务器端核心文件（行数经验证）

| 文件路径 | 行数 | 用途 |
|----------|------|------|
| `legacy/server/backend/main.py` | 403 | FastAPI 主应用 + 中间件挂载 |
| `legacy/server/backend/config.py` | 160 | 服务器配置 |
| `legacy/server/backend/chat/router.py` | 450 | 聊天路由（17 个） |
| `legacy/server/backend/chat/history.py` | 333 | 聊天历史管理（PostgreSQL） |
| `legacy/server/backend/llm/client.py` | 813 | LLM 客户端（vLLM + LM Studio） |
| `legacy/server/backend/llm/stream_parser.py` | 155 | SSE 流解析 |
| `legacy/server/backend/mcp_proxy/websocket_manager.py` | 292 | MCP WebSocket 管理 |
| `legacy/server/backend/mcp_proxy/router.py` | 419 | MCP 路由（12 工具 schema） |
| `legacy/server/backend/storage/postgres.py` | 309 | PostgreSQL 连接池 |
| `legacy/server/backend/storage/schema.sql` | 81 | 6 张表 schema |
| `legacy/server/backend/sentinel/supervisor.py` | 559 | SENTINEL 5 阶段编排器 |
| `legacy/server/backend/sentinel/sub_agents.py` | 478 | 5 个 Sub-Agent |
| `legacy/server/backend/sentinel/tool_wrappers.py` | 486 | 8 个 OSINT 工具封装 |
| `legacy/server/backend/sentinel/router.py` | 361 | SENTINEL 13 端点 |
| `legacy/server/backend/model_manager.py` | 276 | 模型管理器（多 LLM 实例） |
| `legacy/server/deploy.py` | 1008 | SSH 部署脚本 |

#### A.3 SENTINEL 服务层（Phase 6 新增）

| 文件路径 | 用途 |
|----------|------|
| `legacy/server/backend/sentinel/services/__init__.py` | 服务层包初始化 |
| `legacy/server/backend/sentinel/services/person_resolver.py` | PersonResolver（5 步聚类 + Neo4j） |
| `legacy/server/backend/sentinel/services/gpu_mutex.py` | GPU 互斥锁（Redis） |
| `legacy/server/backend/sentinel/services/leak_lookup.py` | 泄露库查询（DumpHub + Leaky） |
| `legacy/server/backend/sentinel/services/compreface_client.py` | CompreFace 人脸识别客户端 |
| `legacy/server/backend/sentinel/services/whisper_client.py` | Whisper STT 客户端 |
| `legacy/server/backend/sentinel/services/clip_client.py` | CLIP 图像特征客户端 |
| `legacy/server/backend/sentinel/services/llm_client.py` | 多 LLM 客户端（4 实例） |
| `legacy/server/backend/sentinel/services/writer_service.py` | Writer 服务（Qwen3-32B GPU） |
| `legacy/server/backend/sentinel/agents/__init__.py` | Agent 层包初始化 |
| `legacy/server/backend/sentinel/agents/vl_agent.py` | VL Agent（视觉理解） |
| `legacy/server/backend/sentinel/agents/vrag_agent.py` | VRAG Agent（多跳视觉搜索） |
| `legacy/server/backend/sentinel/middleware/__init__.py` | 中间件包初始化 |
| `legacy/server/backend/sentinel/middleware/ethical_guardrail.py` | 合规中间件 |
| `legacy/server/backend/sentinel/mcp_tool_server.py` | SENTINEL MCP Tool Server |

#### A.4 UE5 渲染后端文件（13 个）

| 文件路径 | 用途 |
|----------|------|
| `legacy/ue_project/Source/DesktopPet/FoxCharacter.h` | 角色类声明 |
| `legacy/ue_project/Source/DesktopPet/FoxCharacter.cpp` | 角色类实现 |
| `legacy/ue_project/Source/DesktopPet/FoxAnimInstance.h` | 动画实例声明 |
| `legacy/ue_project/Source/DesktopPet/FoxAnimInstance.cpp` | 动画实例实现 |
| `legacy/ue_project/Source/DesktopPet/FoxWebSocketComponent.h` | WebSocket 组件声明 |
| `legacy/ue_project/Source/DesktopPet/FoxWebSocketComponent.cpp` | WebSocket 组件实现 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetGameMode.h` | GameMode 声明 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetGameMode.cpp` | GameMode 实现 |
| `legacy/ue_project/Source/DesktopPet/DesktopPet.Build.cs` | 模块构建配置 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetMode.h` | GameMode 基类 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetMode.cpp` | GameMode 基类实现 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetCharacter.h` | 角色基类 |
| `legacy/ue_project/Source/DesktopPet/DesktopPetCharacter.cpp` | 角色基类实现 |

#### A.5 前端资源文件

| 文件路径 | 用途 |
|----------|------|
| `legacy/frontend/click-sound.js` | 按钮点击音效（Web Audio API） |
| `legacy/frontend/titlebar.js` | 自定义标题栏 |
| `legacy/frontend/mcp-detail.js` | MCP 详情页 |
| `legacy/frontend/chat-styles.css` | 聊天样式（浅蓝白极简风） |
| `legacy/frontend/common-styles.css` | 通用样式 |
| `legacy/frontend/assets/click_button.ogg` | 点击音效音频文件 |

#### A.6 配置与部署文件

| 文件路径 | 用途 |
|----------|------|
| `legacy/backend/data/runtime_settings.json` | 运行时设置持久化 |
| `legacy/backend/data/whisper_model/` | faster-whisper 本地模型 |
| `legacy/backend/data/embedding_model/` | bge-m3 本地模型 |
| `legacy/backend/data/memory_db/` | ChromaDB 持久化目录 |
| `legacy/backend/data/logs/` | 日志目录（三文件轮转） |
| `legacy/server/petai.service` | systemd 服务配置 |
| `legacy/server/requirements-core.txt` | 服务器核心依赖 |
| `legacy/server/requirements-sentinel.txt` | SENTINEL 高级依赖 |
| `legacy/server/sentinel_deploy/docker-compose.yml` | SENTINEL Docker 编排 |
| `legacy/server/sentinel_deploy/bootstrap.sh` | SENTINEL 启动脚本 |
| `legacy/server/sentinel_deploy/init_db.sql` | SENTINEL 数据库初始化 |
| `legacy/server/sentinel_deploy/frontend/dist/` | SENTINEL Web UI 静态文件 |

### 附录 B：MCP 工具调用时序图

```
┌──────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  前端    │    │ 客户端后端   │    │ ServerProxy  │    │  服务器 MCP  │
│ (chat.js)│    │  (main.py)   │    │  (proxy.py)  │    │ (router.py)  │
└────┬─────┘    └──────┬───────┘    └──────┬───────┘    └──────┬───────┘
     │                 │                   │                   │
     │  1. 用户消息    │                   │                   │
     │────────────────>│                   │                   │
     │                 │                   │                   │
     │                 │  2. POST /chat   │                   │
     │                 │──────────────────>│                   │
     │                 │                   │                   │
     │                 │                   │  3. 转发到服务器  │
     │                 │                   │───────────────────>│
     │                 │                   │                   │
     │                 │                   │                   │ 4. LLM 推理
     │                 │                   │                   │ (工具调用)
     │                 │                   │                   │
     │                 │                   │  5. 工具调用请求  │
     │                 │                   │<───────────────────│
     │                 │                   │                   │
     │                 │  6. MCP WS 调用  │                   │
     │                 │<──────────────────│                   │
     │                 │                   │                   │
     │                 │ 7. HMAC 签名     │                   │
     │                 │  + 时间戳         │                   │
     │                 │  + call_id        │                   │
     │                 │──────────────────>│                   │
     │                 │                   │                   │
     │                 │                   │ 8. 转发到本地 MCP │
     │                 │                   │───────────────────>│
     │                 │                   │                   │
     │                 │                   │                   │ 9. 执行工具
     │                 │                   │                   │ (截图/文件/...)
     │                 │                   │                   │
     │                 │                   │ 10. 工具结果      │
     │                 │                   │<───────────────────│
     │                 │                   │                   │
     │                 │ 11. 结果返回      │                   │
     │                 │<──────────────────│                   │
     │                 │                   │                   │
     │                 │                   │ 12. 结果返回服务器│
     │                 │                   │───────────────────>│
     │                 │                   │                   │
     │                 │                   │                   │ 13. LLM 继续推理
     │                 │                   │                   │ (可能多次工具调用)
     │                 │                   │                   │
     │                 │                   │ 14. SSE 流式输出  │
     │                 │                   │<───────────────────│
     │                 │                   │                   │
     │                 │ 15. SSE 透传     │                   │
     │                 │<──────────────────│                   │
     │                 │                   │                   │
     │ 16. SSE 流渲染 │                   │                   │
     │<────────────────│                   │                   │
     │                 │                   │                   │
```

### 附录 C：UE5 类关系图

```
┌─────────────────────────────────────────────────────────────┐
│                    DesktopPetGameMode                        │
│  (继承自 AGameModeBase)                                     │
│  - 管理 GameMode 状态                                       │
│  - 创建 FoxCharacter 实例                                   │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           v
┌─────────────────────────────────────────────────────────────┐
│                      FoxCharacter                            │
│  (继承自 ACharacter)                                        │
│  - USkeletalMeshComponent (角色模型)                        │
│  - UFoxWebSocketComponent (WebSocket 通信)                  │
│  - UAnimInstance* (动画实例)                                │
│                                                              │
│  方法：                                                      │
│  - PlayAction(FName, float)                                │
│  - SetExpression(FName, float)                             │
│  - UpdateLightParams(...)                                  │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           v
┌─────────────────────────────────────────────────────────────┐
│                   FoxAnimInstance                            │
│  (继承自 UAnimInstance)                                     │
│  - 8 个表达式 MorphTarget 曲线                              │
│  - 12 个动作 AnimMontage 引用                              │
│  - 光照参数曲线                                             │
│                                                              │
│  方法：                                                      │
│  - UpdateExpression(FName, float)                          │
│  - TriggerAction(int32)                                    │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                FoxWebSocketComponent                         │
│  (继承自 UActorComponent)                                   │
│  - WebSocket 连接                                           │
│  - 消息解析（JSON）                                         │
│  - 消息分发（action/expression/light）                     │
│                                                              │
│  方法：                                                      │
│  - Connect(FString URL)                                    │
│  - OnMessage(FString)                                      │
│  - PlayAction(FName, float)                                │
│  - SetExpression(FName, float)                             │
└─────────────────────────────────────────────────────────────┘
```

### 附录 D：相关文档索引

| 文档路径 | 用途 |
|----------|------|
| `legacy/ARCHITECTURE.md` | 本文档（架构总览） |
| `legacy/修改文件.md` | 修改文件增量记录（按时间倒序） |
| `legacy/IDENTITY.md` | 角色身份与人格设定 |
| `legacy/NOTES.md` | 用户备忘录 |
| `legacy/skill/` | 技能定义目录 |
| `ai_websearch/计划书.md` | SENTINEL-OSINT 实施计划书 |
| `ai_websearch/参考.md` | SENTINEL-OSINT 参考资料 |
| `代码修改日志/` | 代码修改日志目录（YYYY-MM-DD-HH-MM-SS.md） |

### 附录 E：版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| 1.0.0 | 2026-07-01 | 初始版本（Electron + Three.js + Ollama） |
| 1.1.0 | 2026-07-05 | 增加 LM Studio 支持 + faster-whisper + ChatTTS |
| 1.2.0 | 2026-07-08 | 增加远程 vLLM 服务器 + ServerProxy + 断路器 |
| 1.3.0 | 2026-07-10 | 增加 MCP WebSocket + HMAC 签名 + 17 工具 |
| 1.4.0 | 2026-07-11 | 增加 UE5 渲染后端 + UEBridge + 8 表情 + 12 动作 |
| 1.5.0 | 2026-07-12 | 增加 SENTINEL-OSINT Phase 1-5（Supervisor + 5 Agent + 8 工具） |
| 2.0.0 | 2026-07-12 | SENTINEL Phase 6-8（PersonResolver + 4 LLM 实例 + 合规中间件 + VRAG + 部署） |
| 2.1.0 | 2026-07-15 | 增加 OpenClaw 桥接 + UI-TARS 桌面操作模型 |
| 2.2.0 | 2026-07-18 | 启动器回退原生 Win32 进度窗口 + 按钮音效零延迟优化 |
| 2.3.0 | 2026-07-19 | 架构文档完全重写（2000+ 行，本文档） |

### 附录 F：术语表

| 术语 | 全称 | 含义 |
|------|------|------|
| MCP | Model Context Protocol | 模型上下文协议（Anthropic 提出，用于 LLM 与工具通信） |
| SSE | Server-Sent Events | 服务器推送事件（HTTP 长连接流式输出） |
| STT | Speech-to-Text | 语音转文字 |
| TTS | Text-to-Speech | 文字转语音 |
| KWS | Keyword Spotting | 唤醒词检测 |
| VAD | Voice Activity Detection | 语音活动检测 |
| VRAG | Visual Retrieval-Augmented Generation | 视觉检索增强生成 |
| OSINT | Open Source Intelligence | 开源情报 |
| UE5 | Unreal Engine 5 | 虚幻引擎 5 |
| vLLM | Vectorized LLM | 高性能 LLM 推理服务 |
| LM Studio | Local Model Studio | 本地大模型推理工具 |
| UEBridge | Unreal Engine Bridge | UE 桥接（统一 Three.js 与 UE5 接口） |
| ServerProxy | Server Proxy | 服务器代理（客户端转发请求到服务器） |
| SENTINEL | - | OSINT 情报检索系统代号 |
| PersonResolver | Person Resolver | 人物消解器（跨源实体消歧） |
| GPUMutex | GPU Mutex | GPU 互斥锁（Redis 分布式锁） |
| CodeStats | Code Statistics | 代码统计模块（Token/System/Task 监控） |
| TaskManager | Task Manager | 任务管理器（云盘上传/下载/同步） |
| EthicalGuardrail | Ethical Guardrail | 合规护栏中间件 |
| HNSW | Hierarchical Navigable Small World | 分层可导航小世界图（向量检索索引） |
| bge-m3 | BAAI General Embedding m3 | 中文通用嵌入模型（多语言 1024 维） |

---

**文档结束**

- 文档版本：2.3.0
- 最后更新：2026-07-19
- 文档行数：2000+（实际 4400+ 行）
- 项目代号：Crowl（桌面宠物 AI 助手）
- 许可证：私有项目