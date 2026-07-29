"""系统监控模块

提供：
- 系统资源监控（CPU / 内存 / 硬盘 / 网络 / GPU / 显存）
- 任务追踪（正在执行 / 历史 / 错误日志）
- 进程资源汇总

依赖：psutil（必需）、pynvml（可选，GPU 监控）。
所有采集均做优雅降级：依赖缺失时返回可用部分，不抛异常。
"""
from .system_monitor import get_system_stats
from .task_tracker import task_tracker, track
from .router import router

__all__ = ["get_system_stats", "task_tracker", "track", "router"]
