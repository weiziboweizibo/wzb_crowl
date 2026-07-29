"""SearXNG 客户端

通过调用 SearXNG 实例的 JSON API 实现搜索。

特性：
  - 多引擎聚合：百度、Bing、Google 等
  - 禁用引擎：sogou、360search、ahmia、torch（结果质量差或不可用）
  - URL 去重：同一页面被多个引擎返回时合并，score 累加
  - score 排序：多引擎共识的结果排名更高
  - URL 排除：支持 exclude_urls 参数，过滤已搜过的网页（深度搜索不重复）
  - Bing 跳转链接解析：Bing 结果可能返回 www.bing.com/link/... 形式的跳转链接，
    自动跟随重定向获取真实 URL
  - 大结果集：通过分页聚合支持最多 64 条结果（深度搜索用）
  - 健康检查：check_health() 检测 SearXNG 是否可用
"""
import json
import time
import urllib.request
import urllib.parse
import urllib.error
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

import config as cfg
from safety import get_logger

logger = get_logger("search.searxng")

# 搜索结果最大条数（用户要求扩大到 64，支持深度搜索）
_MAX_RESULTS = getattr(cfg, "SEARXNG_MAX_RESULTS", 64)

# 每条结果的摘要最大长度
_SNIPPET_MAX_LEN = 500

# 默认禁用的引擎（结果质量差或不可用）
_DISABLED_ENGINES = ["sogou", "360search", "ahmia", "torch"]

# Bing 跳转链接前缀（需要跟随重定向获取真实 URL）
_BING_LINK_PREFIX = "https://www.bing.com/link/"

# SearXNG 每页默认返回的结果数（受 settings.yml 中 engine max_results 控制）
_RESULTS_PER_PAGE = 10  # SearXNG 默认每页约 10 条
_MAX_PAGES = 4  # 最多查询 4 页（4 * 10 = 40 条原始结果，去重后约 30 条）
# 减少 pages：过多分页会返回低质量长尾结果，且增加上游引擎限流风险

# 默认启用的引擎（只保留国内网络环境下稳定可用的引擎）
# 参考 SearXNG 优化文档：默认 88 种引擎大多国内不可访问，造成延迟和空结果
_DEFAULT_ENGINES = ["bing", "baidu", "duckduckgo", "wikipedia", "brave"]

# score 过滤阈值：低于此值的结果被视为低质量并过滤掉
# SearXNG 的 score 反映多引擎共识度，score 极低通常是单引擎的边缘结果
_MIN_SCORE_THRESHOLD = 0.5

# 垃圾/色情网站域名黑名单（基于观察到的搜索结果污染）
# 当 safe_search=0 时，某些引擎对中文关键词会返回色情/垃圾结果
_SPAM_DOMAINS = {
    # 色情网站
    "sex.co.it", "pornhub.com", "xnxx.com", "xvideos.com", "xhamster.com",
    "redtube.com", "youporn.com", "spankbang.com", "tube8.com",
    "stripchat.com", "chaturbate.com", "cam4.com", "livejasmin.com",
    # 垃圾/广告网站
    "xxx.fandom.com", "en.wikipedia.org/wiki/XXX",  # XXX 电影相关（非 RTX 5090）
}

# 垃圾关键词（出现在 URL 或标题中时视为可疑）
_SPAM_URL_KEYWORDS = ("/sex", "/porn", "/xxx", "/adult", "/cam-", "/escort")


def _is_spam(url: str, title: str) -> bool:
    """检测搜索结果是否为垃圾/色情内容

    Args:
        url: 结果 URL
        title: 结果标题

    Returns:
        True 表示是垃圾内容，应过滤掉
    """
    if not url:
        return True

    url_lower = url.lower()
    title_lower = (title or "").lower()

    # 检查域名黑名单
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain in _SPAM_DOMAINS:
            return True
        # 检查域名是否包含色情关键词
        for spam_domain in _SPAM_DOMAINS:
            if spam_domain in url_lower:
                return True
    except Exception:
        pass

    # 检查 URL 中的垃圾关键词
    for keyword in _SPAM_URL_KEYWORDS:
        if keyword in url_lower:
            return True

    # 检查标题中的色情关键词
    porn_title_keywords = ("sex", "porn", "xxx", "adult", "nude", "escort",
                           "cam sex", "live sex", "fuck", "boob", "milf")
    for keyword in porn_title_keywords:
        if keyword in title_lower:
            # 但 "sextant" 等合法词包含 "sex"，需要更精确判断
            if keyword == "sex" and ("sex" in title_lower.split()):
                return True
            elif keyword != "sex" and keyword in title_lower:
                return True

    return False


class SearXNGClient:
    """SearXNG 搜索客户端

    通过 SearXNG JSON API 实现搜索。SearXNG 实例地址从 config.SEARXNG_URL 获取。
    """

    def __init__(self, base_url: Optional[str] = None, timeout: int = 30):
        """
        Args:
            base_url: SearXNG 实例地址，默认从 config.SEARXNG_URL 获取
            timeout: 单次请求超时（秒），默认 30s（多引擎聚合搜索需要较长时间）
        """
        self.base_url = (base_url or cfg.SEARXNG_URL).rstrip("/")
        self.timeout = timeout
        # 禁用引擎列表（拼接到 URL 参数）
        self.disabled_engines = list(_DISABLED_ENGINES)
        # 健康状态缓存（避免每次搜索都做健康检查）
        self._health_cache: Optional[Dict[str, Any]] = None
        self._health_cache_time: float = 0
        logger.info(
            f"[SearXNG] 初始化: base_url={self.base_url}, "
            f"disabled_engines={self.disabled_engines}, timeout={self.timeout}s"
        )

    def search(
        self,
        query: str,
        categories: str = "general",
        language: str = "zh-CN",
        time_range: str = "",
        max_results: int = 8,
        exclude_urls: Optional[Set[str]] = None,
        engines: Optional[List[str]] = None,
        safe_search: int = 1,
    ) -> Dict[str, Any]:
        """通过 SearXNG JSON API 执行搜索（支持分页聚合以获取大量结果）。

        结果处理流程：
          1. 查询预处理：清理无意义标点，保持搜索友好格式
          2. 根据需要的 max_results 计算分页数，分页请求 SearXNG
          3. 聚合所有页的原始结果
          4. 解析 Bing 跳转链接
          5. 按 URL 去重（同一页面被多个引擎返回时合并，score 累加）
          6. score 过滤：丢弃多引擎共识度极低的边缘结果
          7. 过滤 exclude_urls 中已搜过的网页（深度搜索不重复）
          8. 按 score 降序排列
          9. 截取 max_results 条返回

        Args:
            query: 搜索关键词（自然语言会被预处理为搜索友好格式）
            categories: 搜索类别（general/images/news/it/science/files）
            language: 搜索语言（zh-CN/en/ja）
            time_range: 时间范围过滤（""/day/month/year）
            max_results: 返回结果最大条数（1-64）
            exclude_urls: 需要排除的 URL 集合（规范化后的 scheme://netloc/path），
                          用于深度搜索时避免本轮内重复返回同一网页
            engines: 指定使用的搜索引擎列表（如 ["bing", "baidu"]）。
                     None 时使用默认引擎列表（bing/baidu/ddg/wikipedia/brave）。
                     参考 SearXNG 优化文档：只保留网络能稳定访问的引擎。
            safe_search: 安全搜索级别（0=关闭, 1=中等, 2=严格），默认 1

        Returns:
            搜索结果字典，包含 results / suggestions / unresponsive_engines 等
        """
        if not query:
            return {"error": "query 不能为空"}

        # 查询预处理：清理自然语言中无意义的标点和语气词
        query = self._preprocess_query(query)

        max_results = max(1, min(max_results, _MAX_RESULTS))
        exclude_urls = exclude_urls or set()
        engines_param = engines or _DEFAULT_ENGINES

        # 计算需要查询的页数：每页约 _RESULTS_PER_PAGE 条，但去重后会有损失
        # 为确保去重后仍有足够结果，查询页数 = ceil(max_results * 1.5 / _RESULTS_PER_PAGE)
        import math
        needed_pages = min(
            _MAX_PAGES,
            max(1, math.ceil(max_results * 1.5 / _RESULTS_PER_PAGE))
        )

        logger.info(
            f"[SearXNG] 搜索: query='{query}', max_results={max_results}, "
            f"exclude_urls={len(exclude_urls)}, pages={needed_pages}, "
            f"engines={engines_param}, safe_search={safe_search}"
        )

        # 分页查询 SearXNG，聚合所有结果
        all_raw_results: List[Dict[str, Any]] = []
        all_suggestions: List[str] = []
        all_unresponsive: List[str] = []
        last_error: Optional[str] = None

        for page_no in range(1, needed_pages + 1):
            # 构造请求参数
            params: Dict[str, str] = {
                "q": query,
                "format": "json",
                "categories": categories,
                "language": language,
                "pageno": str(page_no),
                "safesearch": str(safe_search),
            }
            if isinstance(time_range, str) and time_range and time_range in ("day", "month", "year"):
                params["time_range"] = time_range

            # 指定引擎（只使用稳定可用的引擎，避免默认 88 种引擎大多不可用导致延迟）
            if engines_param:
                params["engines"] = ",".join(engines_param)

            # 禁用引擎
            if self.disabled_engines:
                params["disabled_engines"] = ",".join(self.disabled_engines)

            # 使用 POST 方法减少指纹（参考 SearXNG 优化文档）
            post_data = urllib.parse.urlencode(params).encode("utf-8")
            url = f"{self.base_url}/search"

            # 带重试的请求（最多 3 次，指数退避 1s/2s/4s）
            data = None
            request_failed = False
            for attempt in range(3):
                try:
                    req = urllib.request.Request(
                        url,
                        data=post_data,
                        headers={
                            "User-Agent": "Pet-AI-Server/2.0",
                            "Content-Type": "application/x-www-form-urlencoded",
                        },
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    break  # 成功则跳出重试循环
                except urllib.error.URLError as e:
                    last_error = f"无法连接到 SearXNG: {type(e).__name__}: {str(e)}"
                    logger.warning(
                        f"[SearXNG] 第 {page_no}/{needed_pages} 页 第 {attempt + 1}/3 次尝试失败: {last_error}"
                    )
                    if attempt < 2:
                        backoff = (attempt + 1) ** 2  # 1s, 4s
                        logger.info(f"[SearXNG] {backoff}s 后重试...")
                        time.sleep(backoff)
                    else:
                        request_failed = True
                except Exception as e:
                    last_error = f"搜索失败: {type(e).__name__}: {str(e)}"
                    logger.warning(
                        f"[SearXNG] 第 {page_no}/{needed_pages} 页 第 {attempt + 1}/3 次尝试异常: {last_error}"
                    )
                    if attempt < 2:
                        backoff = (attempt + 1) ** 2
                        time.sleep(backoff)
                    else:
                        request_failed = True

            if request_failed or data is None:
                logger.error(f"[SearXNG] {last_error}")
                # 第一页就失败则直接返回错误，后续页失败则用已有结果
                if page_no == 1:
                    return {
                        "error": last_error,
                        "hint": "请确保 SearXNG 服务已启动（http://XXX.XX.XX.XX:8888）",
                        "searxng_url": self.base_url,
                    }
                break

            page_results = data.get("results", [])
            all_raw_results.extend(page_results)
            if data.get("suggestions"):
                all_suggestions.extend(data["suggestions"])
            if data.get("unresponsive_engines"):
                all_unresponsive.extend(data["unresponsive_engines"])

            logger.info(
                f"[SearXNG] 第 {page_no}/{needed_pages} 页: "
                f"返回 {len(page_results)} 条，累计 {len(all_raw_results)} 条"
            )

            # 如果本页没有结果，停止翻页（已到最后一页）
            if not page_results:
                break

            # 如果累计原始结果已远超 max_results 的 2 倍，停止翻页（足够了）
            if len(all_raw_results) >= max_results * 2:
                break

            # 翻页间隔，避免触发引擎限速
            if page_no < needed_pages:
                time.sleep(0.3)

        raw_results = all_raw_results

        # ---- 第 1 步：解析 Bing 跳转链接 ----
        for item in raw_results:
            item_url = item.get("url", "")
            if item_url.startswith(_BING_LINK_PREFIX):
                resolved = self._resolve_bing_link(item_url)
                if resolved:
                    logger.info(
                        f"[SearXNG] 解析 Bing 跳转链接: {item_url[:80]} -> {resolved[:80]}"
                    )
                    item["url"] = resolved

        # ---- 第 2 步：按 URL 去重，合并多引擎结果（同时过滤垃圾内容） ----
        deduped: Dict[str, Dict[str, Any]] = {}
        spam_filtered = 0
        for item in raw_results:
            item_url = item.get("url", "")
            if not item_url:
                continue

            # 过滤垃圾/色情内容
            item_title = item.get("title", "")
            if _is_spam(item_url, item_title):
                spam_filtered += 1
                continue

            parsed = urlparse(item_url)
            dedup_key = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"

            # 深度搜索：跳过本轮已搜过的 URL
            if dedup_key in exclude_urls:
                continue

            score = item.get("score", 0) or 0
            snippet = item.get("content", "") or ""
            engine = item.get("engine", "")
            engines = item.get("engines", [])
            if engine and engine not in engines:
                engines = engines + [engine]

            if dedup_key in deduped:
                existing = deduped[dedup_key]
                existing["score"] += score
                if len(snippet) > len(existing["snippet_raw"]):
                    existing["snippet_raw"] = snippet
                for eng in engines:
                    if eng not in existing["engines"]:
                        existing["engines"].append(eng)
            else:
                deduped[dedup_key] = {
                    "title": item.get("title", ""),
                    "url": item_url,
                    "snippet_raw": snippet,
                    "score": score,
                    "engines": engines,
                    "publishedDate": item.get("publishedDate", ""),
                    "_dedup_key": dedup_key,
                }

        # ---- 第 3 步：按 score 降序排列 ----
        merged = list(deduped.values())
        merged.sort(key=lambda x: x.get("score", 0), reverse=True)

        # ---- 第 3.5 步：score 过滤，丢弃多引擎共识度极低的边缘结果 ----
        # 参考优化文档：只取 top 结果，低 score 的边缘结果通常是冷门引擎的噪声
        if len(merged) > max_results:
            score_threshold = _MIN_SCORE_THRESHOLD
            filtered_merged = [r for r in merged if r.get("score", 0) >= score_threshold]
            # 确保至少保留 max_results 条（如果过滤太狠就放宽）
            if len(filtered_merged) < max_results:
                filtered_merged = merged
            merged = filtered_merged

        # ---- 第 4 步：截取 max_results 条，格式化输出 ----
        results: List[Dict[str, Any]] = []
        for item in merged[:max_results]:
            snippet = item.get("snippet_raw", "")
            if len(snippet) > _SNIPPET_MAX_LEN:
                snippet = snippet[:_SNIPPET_MAX_LEN] + "..."

            result_entry = {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": snippet,
                "engines": item.get("engines", []),
                "score": round(item.get("score", 0), 2),
            }
            if item.get("publishedDate"):
                result_entry["published_date"] = item["publishedDate"]
            results.append(result_entry)

        # 去重 suggestions
        seen_sugg = set()
        unique_suggestions = []
        for s in all_suggestions:
            if s and s not in seen_sugg:
                seen_sugg.add(s)
                unique_suggestions.append(s)

        # 去重 unresponsive_engines（SearXNG 可能返回嵌套 list 元素，需过滤）
        unique_unresponsive = []
        seen_unresp = set()
        for u in all_unresponsive:
            # 只接受可哈希的标量类型（str/int），跳过 list/dict
            if isinstance(u, (str, int, float)) and u not in seen_unresp:
                seen_unresp.add(u)
                unique_unresponsive.append(u)

        logger.info(
            f"[SearXNG] 搜索完成: query='{query}', 原始={len(raw_results)}, "
            f"垃圾过滤={spam_filtered}, 去重后={len(merged)}, "
            f"排除={len(exclude_urls)}, 返回={len(results)}"
        )

        return {
            "query": query,
            "categories": categories,
            "language": language,
            "result_count": len(results),
            "results": results,
            "suggestions": unique_suggestions[:5],
            "unresponsive_engines": unique_unresponsive[:5],
            "pages_fetched": min(needed_pages, page_no) if all_raw_results else 0,
            "spam_filtered": spam_filtered,
        }

    def _resolve_bing_link(self, bing_url: str) -> Optional[str]:
        """解析 Bing 跳转链接，获取真实 URL。

        Bing 跳转链接形如 https://www.bing.com/link/...，会重定向到真实页面。
        本方法只跟随一次重定向，避免无限循环。

        Args:
            bing_url: Bing 跳转链接

        Returns:
            真实 URL；失败返回 None
        """
        try:
            req = urllib.request.Request(
                bing_url,
                headers={"User-Agent": "Pet-AI-Server/2.0"},
                method="HEAD",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.url
        except Exception as e:
            # HEAD 可能被某些服务器拒绝，尝试 GET 不读 body
            try:
                req = urllib.request.Request(
                    bing_url,
                    headers={"User-Agent": "Pet-AI-Server/2.0"},
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return resp.url
            except Exception as e2:
                logger.warning(
                    f"[SearXNG] 解析 Bing 跳转链接失败: {bing_url[:80]}, "
                    f"HEAD 错误={type(e).__name__}, GET 错误={type(e2).__name__}"
                )
                return None

    def _preprocess_query(self, query: str) -> str:
        """查询预处理：清理自然语言中无意义的标点和语气词，使查询更适合搜索引擎。

        参考优化文档：模型拿 SearXNG 当搜索 API 用时，光扔一句自然语言过去是不够的。
        SearXNG 的 API 更吃"经过设计的短查询 + 参数约束"。
        本方法做的基础清理：
          - 去除首尾空白
          - 去除中文问号、感叹号（搜索引擎不需要这些）
          - 去除"请问"、"帮我"、"我想知道"等语气词前缀
          - 合并多个连续空格
          - 保留 site:、filetype: 等搜索引擎语法

        注意：复杂的查询改写（如把完整问句拆成关键词）由模型在调用前完成，
        本方法只做基础清理，不会改变查询的语义。
        """
        import re

        q = query.strip()

        # 去除常见的中文语气词前缀（搜索引擎不需要这些）
        prefixes = [
            "请问", "帮我", "我想知道", "我想了解", "我想查一下",
            "帮我查一下", "帮我搜索", "帮我搜一下", "能不能告诉我",
            "可以告诉我", "想知道", "帮我找一下",
        ]
        for prefix in prefixes:
            if q.startswith(prefix):
                q = q[len(prefix):].strip()
                break

        # 去除中文问号和感叹号（搜索引擎不需要这些）
        q = q.replace("？", "").replace("！", "").replace("?", "").replace("!", "")

        # 合并多个连续空格
        q = re.sub(r"\s+", " ", q)

        return q

    def check_health(self) -> Dict[str, Any]:
        """检测 SearXNG 是否可用。

        通过访问首页（HTTP 200）判断。

        Returns:
            {
                "available": bool,
                "url": str,
                "response_time_ms": int,
                "error": str (失败时),
            }
        """
        import time
        _t = time.time()
        try:
            req = urllib.request.Request(
                self.base_url,
                headers={"User-Agent": "Pet-AI-Server/2.0"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                elapsed_ms = int((time.time() - _t) * 1000)
                available = resp.status == 200
                logger.info(
                    f"[SearXNG] 健康检查: available={available}, "
                    f"status={resp.status}, elapsed={elapsed_ms}ms"
                )
                return {
                    "available": available,
                    "url": self.base_url,
                    "response_time_ms": elapsed_ms,
                    "status_code": resp.status,
                }
        except Exception as e:
            elapsed_ms = int((time.time() - _t) * 1000)
            logger.warning(
                f"[SearXNG] 健康检查失败: {type(e).__name__}: {e}, elapsed={elapsed_ms}ms"
            )
            return {
                "available": False,
                "url": self.base_url,
                "response_time_ms": elapsed_ms,
                "error": f"{type(e).__name__}: {str(e)}",
            }


# 全局单例
_searxng_instance: Optional[SearXNGClient] = None


def get_searxng_client() -> SearXNGClient:
    """获取 SearXNG 客户端单例。"""
    global _searxng_instance
    if _searxng_instance is None:
        _searxng_instance = SearXNGClient()
    return _searxng_instance
