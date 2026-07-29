"""网络搜索模块

基于 SearXNG 元搜索引擎，提供：
- 多引擎聚合搜索（百度、Bing、Google 等）
- URL 去重 + score 排序
- Bing 跳转链接解析
- 健康检查

SearXNG 地址从 config.SEARXNG_URL 获取。
"""
from .searxng_client import SearXNGClient, get_searxng_client
from .router import router

__all__ = ["SearXNGClient", "get_searxng_client", "router"]
