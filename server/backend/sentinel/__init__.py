"""SENTINEL-OSINT 服务器端情报检索系统

运行在服务器上，利用 EPYC 96C + 1TB RAM 的硬件优势进行深度情报收集。
集成到统一后端的 /sentinel/* 路由。

模块组织：
    config.py        — SENTINEL 专用配置（导入主后端 config）
    models.py        — Pydantic 数据模型
    storage.py       — SQLite 存储（WAL 模式，线程安全）
    tool_wrappers.py — OSINT 工具封装（subprocess + HTTP）
    sub_agents.py    — 5 个 Sub-Agent（账号/邮箱/域名/人脸/ClearWeb）
    supervisor.py    — 编排器（Scope → Research → Reflect → Write）
    router.py        — FastAPI APIRouter（prefix=/sentinel）

集成方式：
    在 main.py 中：
        from sentinel.router import router as sentinel_router
        app.include_router(sentinel_router)
"""
__version__ = "1.0.0"
