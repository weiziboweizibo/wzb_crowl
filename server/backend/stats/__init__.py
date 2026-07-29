"""代码统计模块

由 scc 统计语言/行数/复杂度/字节数，lizard 统计函数级复杂度。
统计结果会缓存到 data/code_stats_cache.json，5 分钟内直接读缓存。

迁移自 legacy/backend/stats/code_stats.py。
"""
from .code_stats import (
    get_code_stats,
    get_cached_stats,
    refresh_stats_cache,
    CodeStats,
)
from .router import router

__all__ = [
    "get_code_stats",
    "get_cached_stats",
    "refresh_stats_cache",
    "CodeStats",
    "router",
]
