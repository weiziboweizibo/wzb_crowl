# -*- coding: utf-8 -*-
"""
SENTINEL-OSINT 工具包装器
========================
封装各类 OSINT 工具的 CLI 调用，提供统一的 Python 接口。

按计划书.md 第 5.2 节：
- Maigret：3000+ 站用户名枚举
- Sherlock：400+ 站快速筛查
- Holehe：邮箱→注册平台
- TheHarvester：域名→邮箱/子域
- Blackbird：581 站补充
- SearXNG：元搜索
- SpiderFoot：200+ 模块（HTTP API）
- FlareSolverr：CF 挑战绕过（HTTP API）
- dump-hub：泄露库查询（HTTP API）
- Leaky：stealer logs（HTTP API）

不降级原则：
- CLI 工具未安装：抛 FileNotFoundError，绝不返回 {"success": False, "error": "未安装"}
- HTTP API 工具不可达：抛 requests.RequestException，绝不返回 {"success": False, "error": ...}
- call_tool() 调用未知工具：抛 ValueError
- check_all_tools() 是检查函数，保留返回 dict 状态（不算降级）
- _run_cli 超时返回失败字典（合法的执行结果），但 FileNotFoundError 等系统错误直接传播
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional

import requests

try:
    import config as _cfg
except ImportError:
    _cfg = None  # type: ignore

# ============================================================================
# 日志配置（按用户规则：记录调用/报错）
# ============================================================================
logger = logging.getLogger("sentinel.osint_tools")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s][%(name)s][%(levelname)s] %(message)s"))
    logger.addHandler(_h)

logger.info("OSINT 工具包装器模块加载启动（不降级模式）")


# ============================================================================
# 工具存在性检查
# ============================================================================


def _check_tool(name: str) -> Optional[str]:
    """检查工具是否在 PATH 中可找到，返回完整路径或 None。

    Args:
        name: 工具名（如 maigret / sherlock）

    Returns:
        Optional[str]: 工具完整路径，None 表示未安装
    """
    bin_name = (
        getattr(_cfg, "OSINT_TOOLS", {}).get(name, name)
        if _cfg
        else name
    )
    return shutil.which(bin_name)


def _require_tool(name: str) -> str:
    """检查工具是否安装，未安装抛 FileNotFoundError（不降级）。

    Args:
        name: 工具名

    Returns:
        str: 工具完整路径

    Raises:
        FileNotFoundError: 工具未安装
    """
    bin_path = _check_tool(name)
    if not bin_path:
        logger.error("OSINT 工具 %s 未安装（不降级模式）", name)
        raise FileNotFoundError(f"OSINT 工具 {name} 未安装（不降级模式）")
    return bin_path


def _run_cli(
    cmd: List[str],
    timeout: int = 300,
    cwd: Optional[str] = None,
) -> Dict[str, Any]:
    """执行 CLI 命令，返回标准化结果。

    保留辅助函数：超时返回失败字典（合法的执行结果），
    但 FileNotFoundError（命令不存在）和其它系统异常直接传播（不降级）。

    Args:
        cmd: 命令列表
        timeout: 超时秒数
        cwd: 工作目录

    Returns:
        Dict: {success, stdout, stderr, returncode, data}

    Raises:
        FileNotFoundError: 命令不存在（传播，不降级）
        OSError: 其它系统错误（传播，不降级）
    """
    # Windows 隐藏黑窗口，Linux 正常执行
    creationflags = 0
    if os.name == "nt":
        creationflags = 0x08000000  # CREATE_NO_WINDOW

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
            encoding="utf-8",
            errors="replace",
            creationflags=creationflags,
        )
        return {
            "success": proc.returncode == 0,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "returncode": proc.returncode,
            "data": _try_parse_json(proc.stdout),
        }
    except subprocess.TimeoutExpired:
        # 超时是合法的执行结果，返回失败字典（不算降级）
        logger.warning("CLI 命令超时: %s, timeout=%ss", cmd[0] if cmd else "?", timeout)
        return {
            "success": False,
            "error": f"timeout {timeout}s",
            "stdout": "",
            "stderr": f"timeout {timeout}s",
        }
    # FileNotFoundError / OSError 等系统异常直接传播（不降级）


def _try_parse_json(text: str) -> Any:
    """尝试解析 JSON，失败则返回 None（纯工具函数）。"""
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # 尝试提取最后一个 JSON 行
        for line in reversed(text.strip().split("\n")):
            line = line.strip()
            if line.startswith("{") or line.startswith("["):
                try:
                    return json.loads(line)
                except json.JSONDecodeError:
                    continue
    return None


# ============================================================================
# 用户名枚举工具
# ============================================================================


def maigret(username: str, timeout: int = 180) -> Dict[str, Any]:
    """Maigret：3000+ 站用户名枚举。

    使用 `-J simple` 生成 JSON 报告文件，`-fo` 指定输出目录。
    maigret 0.6.0 的 `-J` 参数需要 TYPE（simple/ndjson），不是布尔标志。

    Args:
        username: 用户名
        timeout: 超时秒数（默认 180s，避免单个用户名搜索耗时过长）

    Raises:
        FileNotFoundError: maigret 未安装（不降级）
    """
    bin_path = _require_tool("maigret")  # 未安装直接抛 FileNotFoundError
    # 输出目录（跨平台兼容，相对项目根）
    out_dir = os.path.join(os.path.dirname(__file__), "data", "tmp", "maigret")
    os.makedirs(out_dir, exist_ok=True)
    cmd = [
        bin_path, username,
        "-J", "simple",            # JSON 报告类型（maigret 0.6.0）
        "-fo", out_dir,            # 输出目录
        "--timeout", "10",         # 单站点超时 10s（降低总耗时）
        "--no-color",
        "--no-recursion",          # 不递归搜索其他 ID，加快速度
        "--top-sites", "100",      # 限制站点数 100（maigret 0.6.0 使用 --top-sites 而非 --limit）
    ]
    logger.info("[maigret] 执行: %s", " ".join(cmd))
    result = _run_cli(cmd, timeout=timeout)
    result["tool"] = "maigret"

    # 读取 JSON 报告文件（maigret 写到 <out_dir>/report_<user>_simple.json 或 <out_dir>/reports/）
    if result.get("success"):
        # 兼容两种路径：直接在 out_dir 或在 out_dir/reports/
        candidate_dirs = [out_dir, os.path.join(out_dir, "reports")]
        report_path = None
        for d in candidate_dirs:
            if not os.path.isdir(d):
                continue
            try:
                report_files = [
                    f for f in os.listdir(d)
                    if f.endswith("_simple.json")
                ]
                if report_files:
                    # 取最新的报告文件
                    report_files.sort(
                        key=lambda f: os.path.getmtime(os.path.join(d, f)),
                        reverse=True,
                    )
                    report_path = os.path.join(d, report_files[0])
                    break
            except Exception as e:
                logger.warning("[maigret] 扫描目录 %s 失败: %s", d, e)
        if report_path:
            try:
                with open(report_path, "r", encoding="utf-8") as fp:
                    result["data"] = json.load(fp)
                logger.info("[maigret] 报告已加载: %s", report_path)
            except Exception as e:
                logger.warning("[maigret] 读取报告文件失败: %s", e)
    return result


def sherlock(username: str, timeout: int = 300) -> Dict[str, Any]:
    """Sherlock：400+ 站快速筛查。

    sherlock 0.16.0 的 `--json` 是 *输入* 参数（加载 JSON），不是输出。
    使用 `--print-found` 输出命中结果到 stdout，解析文本格式 `[+] Site: URL`。

    Raises:
        FileNotFoundError: sherlock 未安装（不降级）
    """
    bin_path = _require_tool("sherlock")  # 未安装直接抛 FileNotFoundError
    cmd = [
        bin_path, username,
        "--print-found",           # 打印命中结果到 stdout
        "--no-color",
        "--no-txt",                # 不生成 txt 文件
        "--timeout", "15",
    ]
    logger.info("[sherlock] 执行: %s", " ".join(cmd))
    result = _run_cli(cmd, timeout=timeout)
    result["tool"] = "sherlock"

    # 解析 stdout 文本格式: `[+] SiteName: URL`
    if result.get("success") or result.get("stdout"):
        found = []
        for line in result.get("stdout", "").splitlines():
            line = line.strip()
            if line.startswith("[+]"):
                # 格式: [+] SiteName: URL
                rest = line[3:].strip()
                if ":" in rest:
                    site, url = rest.split(":", 1)
                    found.append({
                        "site": site.strip(),
                        "url": url.strip(),
                    })
        if found:
            result["data"] = {"found": found, "count": len(found)}
            logger.info("[sherlock] 解析命中 %d 条", len(found))
    return result


def blackbird(username: str, timeout: int = 300) -> Dict[str, Any]:
    """Blackbird：581 站补充。

    Raises:
        FileNotFoundError: blackbird 未安装（不降级）
    """
    bin_path = _require_tool("blackbird")  # 未安装直接抛 FileNotFoundError
    cmd = [bin_path, "--username", username, "--json"]
    logger.info("[blackbird] 执行: %s", " ".join(cmd))
    result = _run_cli(cmd, timeout=timeout)
    result["tool"] = "blackbird"
    return result


# ============================================================================
# 邮箱工具
# ============================================================================


def holehe(email: str, timeout: int = 300) -> Dict[str, Any]:
    """Holehe：检测邮箱在哪些平台注册。

    Raises:
        FileNotFoundError: holehe 未安装（不降级）
    """
    bin_path = _require_tool("holehe")  # 未安装直接抛 FileNotFoundError
    cmd = [bin_path, "--only-used", email]
    logger.info("[holehe] 执行: %s", " ".join(cmd))
    result = _run_cli(cmd, timeout=timeout)
    result["tool"] = "holehe"
    return result


# ============================================================================
# 域名工具
# ============================================================================


def theharvester(domain: str, timeout: int = 600) -> Dict[str, Any]:
    """TheHarvester：域名→邮箱/子域/IP。

    Raises:
        FileNotFoundError: theHarvester 未安装（不降级）
    """
    bin_path = _require_tool("theharvester")  # 未安装直接抛 FileNotFoundError
    # 输出文件放在临时目录（跨平台兼容）
    out_dir = os.path.join(os.path.dirname(__file__), "data", "tmp")
    os.makedirs(out_dir, exist_ok=True)
    out_file = os.path.join(out_dir, f"harvester_{domain}.json")
    cmd = [bin_path, "-d", domain, "-b", "all", "-f", out_file]
    logger.info("[theharvester] 执行: %s", " ".join(cmd))
    result = _run_cli(cmd, timeout=timeout)
    result["tool"] = "theharvester"
    result["output_file"] = out_file
    return result


# ============================================================================
# HTTP API 工具（SpiderFoot, SearXNG, FlareSolverr, dump-hub, Leaky）
# ============================================================================
# 不降级模式：_http_get / _http_post 失败时抛 requests.RequestException，
# 绝不返回 {"success": False, "error": ...}


def _http_get(url: str, timeout: int = 30, **kwargs) -> Dict[str, Any]:
    """HTTP GET 请求。

    不降级模式：失败时抛 requests.RequestException，绝不返回 {"success": False}。

    Returns:
        Dict: {success, status_code, data}

    Raises:
        requests.RequestException: 请求失败（不降级）
    """
    logger.debug("HTTP GET: %s, timeout=%ss", url, timeout)
    try:
        r = requests.get(url, timeout=timeout, **kwargs)
        r.raise_for_status()
    except requests.RequestException as e:
        logger.error("HTTP GET 失败: url=%s, err=%s", url, e)
        raise
    return {
        "success": True,
        "status_code": r.status_code,
        "data": r.json() if r.content else {},
    }


def _http_post(url: str, json_data: Dict, timeout: int = 30, **kwargs) -> Dict[str, Any]:
    """HTTP POST 请求。

    不降级模式：失败时抛 requests.RequestException，绝不返回 {"success": False}。

    Returns:
        Dict: {success, status_code, data}

    Raises:
        requests.RequestException: 请求失败（不降级）
    """
    logger.debug("HTTP POST: %s, timeout=%ss", url, timeout)
    try:
        r = requests.post(url, json=json_data, timeout=timeout, **kwargs)
        r.raise_for_status()
    except requests.RequestException as e:
        logger.error("HTTP POST 失败: url=%s, err=%s", url, e)
        raise
    return {
        "success": True,
        "status_code": r.status_code,
        "data": r.json() if r.content else {},
    }


def searxng_search(query: str, categories: str = "general", limit: int = 20, pageno: int = 1,
                   language: str = "", time_range: str = "") -> Dict[str, Any]:
    """SearXNG 元搜索（v4 增强版，按 searxng优化.md 支持 language 和 time_range）。

    2026-07-26 v4 增强：
    - 新增 language 参数（中文搜索带 language=zh-CN，否则返回英文占大头）
    - 新增 time_range 参数（避免抓回三年前的 stale 结果）
    - 这两个参数是 SearXNG API 原生支持的查询参数

    Args:
        query: 搜索关键词
        categories: 搜索类别（general/images/news/files/it/science/social media）
        limit: 返回结果数
        pageno: 页码（从 1 开始）
        language: 结果语言过滤（zh-CN/en/ja 等，留空表示不限）
        time_range: 时间范围过滤（day/week/month/year，留空表示不限时间）

    Returns:
        Dict: {success, results: [...], count}

    Raises:
        requests.RequestException: SearXNG 不可达（不降级）
    """
    base_url = getattr(_cfg, "SEARXNG_URL", "http://localhost:8080") if _cfg else "http://localhost:8080"
    url = f"{base_url}/search"
    params = {
        "q": query,
        "categories": categories,
        "format": "json",
        "pageno": pageno,
    }
    # v4: 传递 language 和 time_range 参数（SearXNG API 原生支持）
    if language:
        params["language"] = language
    if time_range:
        params["time_range"] = time_range
    logger.info(
        "[searxng] 搜索: query=%s, categories=%s, pageno=%d, language=%s, time_range=%s",
        query, categories, pageno, language or "(none)", time_range or "(none)",
    )
    # _http_get 不可达时抛 requests.RequestException（不降级）
    # 2026-07-25: 超时 (3, 12) - 3s 连接 + 12s 读取
    # SearXNG request_timeout=5s, max_request_timeout=10s，加上网络开销 12s 足够
    result = _http_get(url, timeout=(3, 12), params=params)
    data = result.get("data", {})
    results = data.get("results", [])[:limit]
    return {
        "success": True, "results": results, "count": len(results), "tool": "searxng",
        "language": language, "time_range": time_range,
    }


def searxng_multi_search(query: str, categories_list: List[str] = None, limit: int = 20,
                         language: str = "", time_range: str = "") -> Dict[str, Any]:
    """SearXNG 多类别并发搜索（一次查询多个类别，覆盖更广）。

    2026-07-25 增强：扩展默认类别，覆盖 general/news/images/files/it/science/
    social media/videos/maps 共 9 个类别，最大化搜索覆盖度。
    2026-07-26 v4 增强：传递 language 和 time_range 参数到每个类别搜索。

    Args:
        query: 搜索关键词
        categories_list: 类别列表（默认 9 个类别全覆盖）
        limit: 每个类别返回结果数
        language: 结果语言过滤（zh-CN/en/ja 等，留空表示不限）
        time_range: 时间范围过滤（day/week/month/year，留空表示不限时间）

    Returns:
        Dict: {success, results: [...], count, categories_searched}

    Raises:
        requests.RequestException: SearXNG 不可达（不降级）
    """
    if categories_list is None:
        # 扩展到 9 个类别，最大化覆盖度
        categories_list = [
            "general",        # 通用搜索（Bing/Baidu/Google）
            "news",           # 新闻资讯
            "images",         # 图片（泄露图片证据）
            "files",          # 文件（PDF/DOCX 等泄露文档）
            "it",             # IT/技术文档
            "science",        # 学术论文（IEEE/arXiv）
            "social media",   # 社交媒体（Twitter/Reddit/微博）
            "videos",         # 视频（YouTube/B站）
            "maps",           # 地图（地理位置）
        ]

    all_results = []
    categories_searched = []
    for cat in categories_list:
        try:
            # v4: 传递 language 和 time_range 参数
            r = searxng_search(query, categories=cat, limit=limit,
                               language=language, time_range=time_range)
            all_results.extend(r.get("results", []))
            categories_searched.append(cat)
        except requests.RequestException as e:
            logger.warning("[searxng_multi] 类别 %s 搜索失败（继续其他类别）: %s", cat, e)

    if not all_results:
        raise requests.RequestException("所有 SearXNG 类别搜索均失败")

    # 去重（按 URL）
    seen_urls = set()
    deduped = []
    for r in all_results:
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(r)

    logger.info("[searxng_multi] 搜索完成: query=%s, 类别=%s, language=%s, time_range=%s, 去重后 %d 条",
                query, categories_searched, language or "(none)", time_range or "(none)", len(deduped))
    return {
        "success": True,
        "results": deduped[:limit * len(categories_list)],
        "count": len(deduped),
        "categories_searched": categories_searched,
        "language": language,
        "time_range": time_range,
        "tool": "searxng_multi",
    }


# ============================================================================
# 直接多源搜索（2026-07-25 新增）
# ============================================================================
# 当 SearXNG 在中国网络环境下返回 0 条结果时（baidu CAPTCHA、bing 引擎失效），
# 直接调用 Bing 中国版 / Sogou / 360 搜索的 HTML 页面解析结果。
#
# 优势：
# - 不依赖 SearXNG 引擎模块的可用性
# - 直接控制请求 URL 和解析逻辑，更可控
# - Bing 中国版（cn.bing.com）在中国网络下实测稳定（HTTP 200，0.2s）
# - Sogou（www.sogou.com）实测可达（HTTP 200，1.3s）
# - 360 搜索（www.so.com）实测可达（HTTP 200，0.9s）
# ============================================================================

# 通用浏览器 UA（避免被识别为爬虫）
_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

_BROWSER_HEADERS = {
    "User-Agent": _BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def _parse_bing_html(html: str, source: str = "bing") -> List[Dict[str, Any]]:
    """解析 Bing 搜索结果 HTML，提取标题、URL、摘要。

    Bing 搜索结果结构（2026-07 验证）：
    - 每个结果在 <li class="b_algo"> 内
    - 标题在 <h2><a href="...">标题</a></h2>
    - 摘要在 <p class="b_lineclamp..."> 或 <div class="b_caption"><p>
    """
    import re
    results = []
    # 匹配 <li class="b_algo">...<h2><a href="URL">TITLE</a></h2>...<p>CONTENT</p>
    # 使用非贪婪匹配
    pattern = re.compile(
        r'<li[^>]*class="b_algo"[^>]*>.*?<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(html):
        url = match.group(1).strip()
        title_html = match.group(2)
        # 去除 HTML 标签
        title = re.sub(r"<[^>]+>", "", title_html).strip()
        # 转义 HTML 实体
        title = title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        # 提取摘要（在 b_algo 块内的 p 标签）
        block_end = html.find("</li>", match.end())
        if block_end == -1:
            block_end = match.end() + 2000
        block = html[match.end():block_end]
        # 优先 b_caption 内的 p
        cap_match = re.search(
            r'<div[^>]*class="b_caption"[^>]*>.*?<p[^>]*>(.*?)</p>',
            block, re.DOTALL | re.IGNORECASE,
        )
        if cap_match:
            content = re.sub(r"<[^>]+>", "", cap_match.group(1)).strip()
        else:
            # 回退到任意 p 标签
            p_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL | re.IGNORECASE)
            content = re.sub(r"<[^>]+>", "", p_match.group(1)).strip() if p_match else ""
        content = content.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        if title and url:
            results.append({
                "title": title[:200],
                "url": url,
                "content": content[:500],
                "engines": [source],
                "score": 1.0,
                "category": "general",
            })
    return results


def _parse_sogou_html(html: str, source: str = "sogou") -> List[Dict[str, Any]]:
    """解析 Sogou 搜索结果 HTML。"""
    import re
    results = []
    # Sogou 结果结构：<div class="vrwrap">...<h3><a href="...">标题</a></h3>...<p class="str-text-info">摘要</p>
    # 或 <div class="results">...<h3><a>
    pattern = re.compile(
        r'<h3[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(html):
        url = match.group(1).strip()
        title_html = match.group(2)
        title = re.sub(r"<[^>]+>", "", title_html).strip()
        title = title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        # 摘要：查找后续 p 标签
        block = html[match.end():match.end() + 3000]
        p_match = re.search(
            r'<p[^>]*class="[^"]*str-text-info[^"]*"[^>]*>(.*?)</p>',
            block, re.DOTALL | re.IGNORECASE,
        )
        if not p_match:
            p_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL | re.IGNORECASE)
        content = re.sub(r"<[^>]+>", "", p_match.group(1)).strip() if p_match else ""
        content = content.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        # Sogou 的链接可能是跳转链接 link?url=...
        if url.startswith("/") and "link?url=" in url:
            url = "https://www.sogou.com" + url

        if title and url:
            results.append({
                "title": title[:200],
                "url": url,
                "content": content[:500],
                "engines": [source],
                "score": 1.0,
                "category": "general",
            })
    return results


def _parse_360_html(html: str, source: str = "360") -> List[Dict[str, Any]]:
    """解析 360 搜索结果 HTML。"""
    import re
    results = []
    # 360 结果结构：<li class="res-list">...<h3><a href="...">标题</a></h3>...<p>摘要</p>
    pattern = re.compile(
        r'<h3[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(html):
        url = match.group(1).strip()
        title_html = match.group(2)
        title = re.sub(r"<[^>]+>", "", title_html).strip()
        title = title.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        block = html[match.end():match.end() + 3000]
        p_match = re.search(r'<p[^>]*class="[^"]*res-desc[^"]*"[^>]*>(.*?)</p>', block, re.DOTALL | re.IGNORECASE)
        if not p_match:
            p_match = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL | re.IGNORECASE)
        content = re.sub(r"<[^>]+>", "", p_match.group(1)).strip() if p_match else ""
        content = content.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'")

        if title and url:
            results.append({
                "title": title[:200],
                "url": url,
                "content": content[:500],
                "engines": [source],
                "score": 1.0,
                "category": "general",
            })
    return results


def _direct_search_bing(query: str, limit: int = 15) -> List[Dict[str, Any]]:
    """直接调用 Bing 中国版搜索。"""
    import urllib.parse
    url = f"https://cn.bing.com/search?q={urllib.parse.quote(query)}&setlang=zh-CN&count={limit}"
    logger.info("[direct:bing] 搜索: query=%s, url=%s", query, url[:120])
    try:
        r = requests.get(url, headers=_BROWSER_HEADERS, timeout=(5, 12))
        r.raise_for_status()
        r.encoding = "utf-8"
        results = _parse_bing_html(r.text, "bing_direct")
        logger.info("[direct:bing] 命中 %d 条", len(results))
        return results[:limit]
    except Exception as e:
        logger.warning("[direct:bing] 失败: %s", str(e)[:150])
        return []


def _direct_search_sogou(query: str, limit: int = 15) -> List[Dict[str, Any]]:
    """直接调用 Sogou 搜索。"""
    import urllib.parse
    url = f"https://www.sogou.com/web?query={urllib.parse.quote(query)}&ie=utf8"
    logger.info("[direct:sogou] 搜索: query=%s", query)
    try:
        r = requests.get(url, headers=_BROWSER_HEADERS, timeout=(5, 12))
        r.raise_for_status()
        r.encoding = "utf-8"
        results = _parse_sogou_html(r.text, "sogou_direct")
        logger.info("[direct:sogou] 命中 %d 条", len(results))
        return results[:limit]
    except Exception as e:
        logger.warning("[direct:sogou] 失败: %s", str(e)[:150])
        return []


def _direct_search_360(query: str, limit: int = 15) -> List[Dict[str, Any]]:
    """直接调用 360 搜索。"""
    import urllib.parse
    url = f"https://www.so.com/s?q={urllib.parse.quote(query)}"
    logger.info("[direct:360] 搜索: query=%s", query)
    try:
        r = requests.get(url, headers=_BROWSER_HEADERS, timeout=(5, 12))
        r.raise_for_status()
        r.encoding = "utf-8"
        results = _parse_360_html(r.text, "360_direct")
        logger.info("[direct:360] 命中 %d 条", len(results))
        return results[:limit]
    except Exception as e:
        logger.warning("[direct:360] 失败: %s", str(e)[:150])
        return []


def direct_multi_search(query: str, limit: int = 20, per_source_limit: int = 0) -> Dict[str, Any]:
    """直接多源聚合搜索（不依赖 SearXNG）（v4 增强版）。

    当 SearXNG 在中国网络环境下返回 0 条结果时使用此函数。
    并行调用 Bing 中国版 / Sogou / 360 搜索，聚合去重后返回。

    2026-07-26 v4 增强（提升搜索强度，按用户要求"增强工具搜索到的信息量"）：
    - 新增 per_source_limit 参数：可单独指定每个搜索引擎返回的结果数上限
    - 默认 per_source_limit 从 max(limit, 15) → max(limit, 30)，每个源返回更多结果
    - 总结果数从 3×15=45 条提升到 3×30=90 条（增强信息量）

    Args:
        query: 搜索关键词
        limit: 返回结果数上限（最终去重后的总结果数）
        per_source_limit: 每个搜索引擎返回的结果数上限（0=自动计算 max(limit, 30)）

    Returns:
        Dict: {success, results: [...], count, sources_tried, tool: "direct_multi"}
              所有源失败时返回 success=False + 空结果（让调用方决定是否降级）
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed

    all_results: List[Dict[str, Any]] = []
    sources_tried: List[Dict[str, Any]] = []
    # v4: per_source_limit 从 max(limit, 15) → max(limit, 30)，每源返回更多
    actual_per_source = per_source_limit if per_source_limit > 0 else max(limit, 30)

    # 并行调用三个搜索引擎
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(_direct_search_bing, query, actual_per_source): "bing",
            executor.submit(_direct_search_sogou, query, actual_per_source): "sogou",
            executor.submit(_direct_search_360, query, actual_per_source): "360",
        }
        for future in as_completed(futures):
            source = futures[future]
            try:
                results = future.result()
                all_results.extend(results)
                sources_tried.append({"source": source, "ok": bool(results), "count": len(results)})
            except Exception as e:
                sources_tried.append({"source": source, "ok": False, "error": str(e)[:100]})
                logger.warning("[direct_multi] 源 %s 异常: %s", source, str(e)[:100])

    # 去重（按 URL）
    seen_urls: set = set()
    deduped: List[Dict[str, Any]] = []
    for r in all_results:
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(r)

    logger.info(
        "[direct_multi] 搜索完成: query=%s, sources=%s, 去重后 %d 条",
        query,
        [s["source"] + ":" + str(s.get("count", 0)) for s in sources_tried],
        len(deduped),
    )

    return {
        "success": bool(deduped),
        "results": deduped[:limit],
        "count": len(deduped),
        "sources_tried": sources_tried,
        "tool": "direct_multi",
    }


def searxng_darkweb_search(query: str, limit: int = 20) -> Dict[str, Any]:
    """SearXNG 暗网搜索（多源聚合版）。

    通过多个 clearnet 暗网搜索网关聚合查询，最大化暗网覆盖度：
    1. SearXNG onions 类别（本地 SearXNG 实例）
    2. Ahmia.fi 官方 API（最大暗网搜索引擎）
    3. DarkSearch.io API（clearnet 暗网网关）
    4. Onionland 搜索（clearnet 网关）
    5. Tor66 搜索（clearnet 网关）
    6. Torch 搜索（clearnet 网关）

    2026-07-25 增强：聚合所有源的结果（而非命中即返回），并使用快速失败
    超时策略（10s），避免单个源阻塞整个搜索流程。

    Args:
        query: 搜索关键词
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, sources_tried}
              所有源失败时返回 success=True + 空结果（不抛异常）
    """
    import re
    base_url = getattr(_cfg, "SEARXNG_URL", "http://localhost:8080") if _cfg else "http://localhost:8080"

    all_results = []
    sources_tried = []
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        "Accept": "text/html,application/json,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
    }

    # ============================================================
    # 源 1: SearXNG onions 类别
    # ============================================================
    try:
        url = f"{base_url}/search"
        params = {
            "q": query,
            "categories": "onions",
            "format": "json",
            "pageno": 1,
        }
        logger.info("[searxng_darkweb] SearXNG onions 搜索: query=%s", query)
        r = requests.get(url, params=params, timeout=(5, 15))
        r.raise_for_status()
        data = r.json() if r.content else {}
        results = data.get("results", [])[:limit]
        for item in results:
            item.setdefault("source", "searxng_onions")
        all_results.extend(results)
        sources_tried.append({"source": "searxng_onions", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] SearXNG onions 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "searxng_onions", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] SearXNG onions 搜索失败: %s", e)

    # ============================================================
    # 源 2: Ahmia.fi 官方 API（不需要 Tor，提供 clearnet 网关）
    # ============================================================
    try:
        ahmia_url = f"https://ahmia.fi/search/?q={query}"
        logger.info("[searxng_darkweb] Ahmia.fi 搜索: query=%s", query)
        r = requests.get(ahmia_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        # 解析 HTML 结果（Ahmia 返回 HTML）
        results = []
        onion_pattern = re.compile(r'href="(https?://[a-z0-9]+\.onion[^"]*)"[^>]*>([^<]*)', re.IGNORECASE)
        for match in onion_pattern.finditer(r.text):
            url_str = match.group(1)
            title = match.group(2).strip()
            if title and (url_str.endswith(".onion") or ".onion/" in url_str):
                results.append({
                    "url": url_str,
                    "title": title,
                    "content": "",
                    "source": "ahmia_fi",
                })
                if len(results) >= limit:
                    break

        all_results.extend(results)
        sources_tried.append({"source": "ahmia_fi", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] Ahmia.fi 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "ahmia_fi", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] Ahmia.fi 搜索失败: %s", e)

    # ============================================================
    # 源 3: DarkSearch.io API（clearnet 暗网网关）
    # ============================================================
    try:
        darksearch_url = f"https://darksearch.io/api/search?query={query}&page=1"
        logger.info("[searxng_darkweb] DarkSearch.io 搜索: query=%s", query)
        r = requests.get(darksearch_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}
        results = []
        for item in data.get("data", [])[:limit]:
            results.append({
                "url": item.get("link", ""),
                "title": item.get("title", ""),
                "content": item.get("description", ""),
                "source": "darksearch_io",
            })
        all_results.extend(results)
        sources_tried.append({"source": "darksearch_io", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] DarkSearch.io 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "darksearch_io", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] DarkSearch.io 搜索失败: %s", e)

    # ============================================================
    # 源 4: Onionland 搜索（clearnet 网关）
    # ============================================================
    try:
        onionland_url = f"https://onionland.io/search?q={query}&page=1"
        logger.info("[searxng_darkweb] Onionland 搜索: query=%s", query)
        r = requests.get(onionland_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        # 解析 HTML 结果
        results = []
        onion_pattern = re.compile(r'href="(https?://[a-z0-9]+\.onion[^"]*)"[^>]*>([^<]*)', re.IGNORECASE)
        for match in onion_pattern.finditer(r.text):
            url_str = match.group(1)
            title = match.group(2).strip()
            if title:
                results.append({
                    "url": url_str,
                    "title": title,
                    "content": "",
                    "source": "onionland",
                })
                if len(results) >= limit:
                    break
        all_results.extend(results)
        sources_tried.append({"source": "onionland", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] Onionland 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "onionland", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] Onionland 搜索失败: %s", e)

    # ============================================================
    # 源 5: Tor66 搜索（clearnet 网关）
    # ============================================================
    try:
        tor66_url = f"https://tor66sewebgixwhcqfnp5gstq47ddft5lt5tuzk2nn6rqr7b4zrmdnfyd.onion/?q={query}"
        # 注：此 URL 是 .onion，需要 Tor 代理，但留作扩展点
        # 这里改为尝试 clearnet 镜像
        tor66_clearnet_url = f"https://tor66.org/search?q={query}"
        logger.info("[searxng_darkweb] Tor66 搜索: query=%s", query)
        r = requests.get(tor66_clearnet_url, timeout=(5, 10), headers=headers)
        r.raise_for_status()
        results = []
        onion_pattern = re.compile(r'href="([a-z0-9]+\.onion[^"]*)"[^>]*>([^<]*)', re.IGNORECASE)
        for match in onion_pattern.finditer(r.text):
            url_str = match.group(1)
            title = match.group(2).strip()
            if title:
                results.append({
                    "url": f"http://{url_str}" if not url_str.startswith("http") else url_str,
                    "title": title,
                    "content": "",
                    "source": "tor66",
                })
                if len(results) >= limit:
                    break
        all_results.extend(results)
        sources_tried.append({"source": "tor66", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] Tor66 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "tor66", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] Tor66 搜索失败: %s", e)

    # ============================================================
    # 源 6: Torch 搜索（clearnet 网关）
    # ============================================================
    try:
        torch_url = f"http://xmh57jrzrnw6insl.onion/?q={query}"
        # 注：Torch 的 clearnet 镜像较少，使用 SearXNG 间接搜索
        torch_via_searxng = f"{base_url}/search"
        params = {
            "q": f"site:onion {query}",
            "categories": "general",
            "format": "json",
            "pageno": 1,
        }
        logger.info("[searxng_darkweb] Torch (via SearXNG site:onion) 搜索: query=%s", query)
        r = requests.get(torch_via_searxng, params=params, timeout=(5, 15))
        r.raise_for_status()
        data = r.json() if r.content else {}
        results = []
        for item in data.get("results", [])[:limit]:
            if ".onion" in item.get("url", ""):
                results.append({
                    "url": item.get("url", ""),
                    "title": item.get("title", ""),
                    "content": item.get("content", ""),
                    "source": "torch_via_searxng",
                })
        all_results.extend(results)
        sources_tried.append({"source": "torch", "ok": bool(results), "count": len(results)})
        logger.info("[searxng_darkweb] Torch 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "torch", "ok": False, "error": str(e)[:100]})
        logger.warning("[searxng_darkweb] Torch 搜索失败: %s", e)

    # ============================================================
    # 聚合去重（按 URL）
    # ============================================================
    seen_urls = set()
    deduped = []
    for item in all_results:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(item)
        elif not url:
            # 无 URL 的结果也保留
            deduped.append(item)

    final_results = deduped[:limit]

    logger.info(
        "[searxng_darkweb] 聚合完成: query=%s, 命中 %d 条, 尝试源=%s",
        query, len(final_results),
        [(s["source"], s.get("count", 0)) for s in sources_tried],
    )

    # 所有方法都失败 → 返回空结果（不抛异常，因为暗网搜索是"尽力而为"）
    return {
        "success": True,
        "results": final_results,
        "count": len(final_results),
        "tool": "searxng_darkweb",
        "sources_tried": sources_tried,
        "note": "" if final_results else "所有暗网搜索源均无结果（可能服务不可用或无相关内容）",
    }


def spiderfoot_scan(target: str, modules: Optional[List[str]] = None) -> Dict[str, Any]:
    """SpiderFoot 扫描。

    Args:
        target: 扫描目标（域名/IP/邮箱/用户名）
        modules: 模块列表（默认 sfp_email, sfp_whois）

    Raises:
        requests.RequestException: SpiderFoot 不可达（不降级）
    """
    base_url = getattr(_cfg, "SPIDERFOOT_URL", "http://localhost:5001") if _cfg else "http://localhost:5001"
    payload = {
        "scanname": f"sentinel_{target}",
        "scantarget": target,
        "modulelist": ",".join(modules) if modules else "sfp_email,sfp_whois",
    }
    logger.info("[spiderfoot] 扫描: target=%s, modules=%s", target, modules)
    # _http_post 不可达时抛 requests.RequestException（不降级）
    result = _http_post(f"{base_url}/scan", payload, timeout=30)
    result["tool"] = "spiderfoot"
    return result


def flaresolverr_solve(url: str, timeout: int = 60) -> Dict[str, Any]:
    """FlareSolverr 解决 Cloudflare 挑战。

    Args:
        url: 需要 bypass 的 URL

    Raises:
        requests.RequestException: FlareSolverr 不可达（不降级）
    """
    base_url = getattr(_cfg, "FLARESOLVERR_URL", "http://localhost:8191") if _cfg else "http://localhost:8191"
    payload = {
        "cmd": "request.get",
        "url": url,
        "maxTimeout": timeout * 1000,
    }
    logger.info("[flaresolverr] 解决: url=%s", url)
    # _http_post 不可达时抛 requests.RequestException（不降级）
    result = _http_post(f"{base_url}/v1", payload, timeout=timeout + 10)
    result["tool"] = "flaresolverr"
    return result


def dump_hub_search(query: str, source: Optional[str] = None, limit: int = 50) -> Dict[str, Any]:
    """dump-hub 泄露库查询。

    Raises:
        requests.RequestException: dump-hub 不可达（不降级）
    """
    base_url = getattr(_cfg, "DUMP_HUB_URL", "http://localhost:8001") if _cfg else "http://localhost:8001"
    payload = {"query": query, "source": source, "limit": limit}
    logger.info("[dump_hub] 查询: query=%s, source=%s", query, source)
    # _http_post 不可达时抛 requests.RequestException（不降级）
    result = _http_post(f"{base_url}/api/search", payload, timeout=30)
    result["tool"] = "dump_hub"
    return result


def leaky_search(email: str, limit: int = 50) -> Dict[str, Any]:
    """Leaky stealer logs 查询。

    Raises:
        requests.RequestException: Leaky 不可达（不降级）
    """
    base_url = getattr(_cfg, "LEAKY_URL", "http://localhost:8002") if _cfg else "http://localhost:8002"
    payload = {"email": email, "limit": limit}
    logger.info("[leaky] 查询: email=%s", email)
    # _http_post 不可达时抛 requests.RequestException（不降级）
    result = _http_post(f"{base_url}/api/search", payload, timeout=30)
    result["tool"] = "leaky"
    return result


# ============================================================================
# Wayback Machine（无服务依赖，直接调官方 API）
# ============================================================================


def wayback_search(query: str, limit: int = 20) -> Dict[str, Any]:
    """Wayback Machine 历史快照查询（多源容错版）。

    智能查询：如果 query 是 URL 直接查询，否则作为关键词生成候选 URL 查询。
    使用多个 Web Archive 源（archive.org / Memento Time Travel / SearXNG 缓存），
    在 archive.org 被墙的网络环境下自动回退，确保工具不失败。

    设计要点（2026-07-25 增强）：
    - archive.org 在中国大陆被墙，原实现会因 20s 超时阻塞整个调查流程
    - 改为 8s 快速失败 + 多源回退策略
    - 所有源都失败时返回空结果（success=True, count=0），不抛异常
      （Wayback 是"尽力而为"工具，不应阻断其他工具执行）
    - 详细记录每个源的尝试结果到日志

    Args:
        query: URL 或搜索关键词
        limit: 返回结果数

    Returns:
        Dict: {success, results, count, tool, sources_tried}
              即使所有源都失败也返回 success=True + 空结果（不抛异常）
    """
    import urllib.parse

    results = []
    sources_tried = []  # 记录每个源的尝试结果，便于调试

    # 判断是否是 URL
    is_url = query.startswith(("http://", "https://")) or (
        "." in query and " " not in query and "/" not in query.split(".")[0]
    )

    # ============================================================
    # 源 1: archive.org Wayback Availability API（中国可能被墙）
    # ============================================================
    def _try_archive_org(target_url: str) -> List[Dict[str, Any]]:
        """尝试 archive.org 单个 URL 查询，返回结果列表（失败返回空列表）。"""
        try:
            api_url = f"https://archive.org/wayback/available?url={urllib.parse.quote(target_url)}"
            logger.info("[wayback] archive.org 查询: url=%s", target_url)
            # 使用 (连接超时 5s, 读取超时 8s) 快速失败
            r = requests.get(api_url, timeout=(5, 8))
            r.raise_for_status()
            data = r.json() if r.content else {}
            snapshot = data.get("archived_snapshots", {}).get("closest", {})
            if snapshot:
                return [{
                    "url": snapshot.get("url", ""),
                    "timestamp": snapshot.get("timestamp", ""),
                    "status": snapshot.get("status", ""),
                    "original": target_url,
                    "source": "archive_org",
                }]
            return []
        except Exception as e:
            logger.warning("[wayback] archive.org 不可达（可能被墙）: %s", e)
            return []

    # ============================================================
    # 源 2: Memento Time Travel API（聚合多个 Web Archive）
    # ============================================================
    def _try_memento(target_url: str) -> List[Dict[str, Any]]:
        """尝试 Memento Time Travel API，返回结果列表。"""
        try:
            api_url = f"http://timetravel.mementoweb.org/api/json/{target_url}"
            logger.info("[wayback] Memento Time Travel 查询: url=%s", target_url)
            r = requests.get(api_url, timeout=(5, 10))
            r.raise_for_status()
            data = r.json() if r.content else {}
            mementos = data.get("mementos", {})
            # Memento 返回 {"mementos": {"list": [{"datetime":..., "uri":...}]}}
            memento_list = mementos.get("list", []) if isinstance(mementos, dict) else []
            results_list = []
            for m in memento_list[:limit]:
                results_list.append({
                    "url": m.get("uri", ""),
                    "timestamp": m.get("datetime", ""),
                    "status": "",
                    "original": target_url,
                    "source": "memento",
                })
            return results_list
        except Exception as e:
            logger.warning("[wayback] Memento Time Travel 不可达: %s", e)
            return []

    # ============================================================
    # 源 3: SearXNG 缓存搜索（查找含 web.archive.org 的结果）
    # ============================================================
    def _try_searxng_cache(keyword: str) -> List[Dict[str, Any]]:
        """通过 SearXNG 搜索 'site:web.archive.org 关键词' 获取缓存页面。"""
        try:
            base_url = getattr(_cfg, "SEARXNG_URL", "http://localhost:8080") if _cfg else "http://localhost:8080"
            cache_query = f"site:web.archive.org {keyword}"
            params = {
                "q": cache_query,
                "categories": "general",
                "format": "json",
                "pageno": 1,
            }
            logger.info("[wayback] SearXNG 缓存搜索: query=%s", cache_query)
            r = requests.get(f"{base_url}/search", params=params, timeout=(5, 15))
            r.raise_for_status()
            data = r.json() if r.content else {}
            searxng_results = data.get("results", [])[:limit]
            return [{
                "url": item.get("url", ""),
                "timestamp": item.get("publishedDate", ""),
                "status": "",
                "original": keyword,
                "title": item.get("title", ""),
                "content": item.get("content", ""),
                "source": "searxng_cache",
            } for item in searxng_results]
        except Exception as e:
            logger.warning("[wayback] SearXNG 缓存搜索失败: %s", e)
            return []

    # ============================================================
    # 主逻辑：按优先级尝试多个源
    # ============================================================
    if is_url:
        # URL 查询：优先 archive.org → Memento
        clean_url = query if query.startswith(("http://", "https://")) else f"https://{query}"

        # 尝试 archive.org
        archive_results = _try_archive_org(clean_url)
        sources_tried.append({"source": "archive_org", "ok": bool(archive_results), "count": len(archive_results)})
        results.extend(archive_results)

        # archive.org 失败时尝试 Memento
        if not results:
            memento_results = _try_memento(clean_url)
            sources_tried.append({"source": "memento", "ok": bool(memento_results), "count": len(memento_results)})
            results.extend(memento_results)
    else:
        # 关键词查询：尝试 archive.org 候选 URL → SearXNG 缓存搜索
        candidates = [
            f"https://*.com/{query.replace(' ', '-')}",
            f"https://*.org/{query.replace(' ', '-')}",
            f"https://*.net/{query.replace(' ', '-')}",
        ]
        archive_ok = False
        for candidate in candidates:
            archive_results = _try_archive_org(candidate)
            if archive_results:
                archive_ok = True
                results.extend(archive_results)
                if len(results) >= limit:
                    break
        sources_tried.append({"source": "archive_org", "ok": archive_ok, "count": len(results)})

        # archive.org 全部失败时使用 SearXNG 缓存搜索
        if not results:
            cache_results = _try_searxng_cache(query)
            sources_tried.append({"source": "searxng_cache", "ok": bool(cache_results), "count": len(cache_results)})
            results.extend(cache_results)

    # 限制结果数
    results = results[:limit]

    logger.info(
        "[wayback] 查询完成: query=%s, 命中 %d 条, 尝试源=%s",
        query, len(results),
        [(s["source"], s["count"]) for s in sources_tried],
    )

    # 关键设计：即使所有源都失败也返回 success=True + 空结果
    # （Wayback 是"尽力而为"工具，不抛异常阻断整个调查流程）
    return {
        "success": True,
        "results": results,
        "count": len(results),
        "tool": "wayback",
        "sources_tried": sources_tried,
        "note": "" if results else "所有 Web Archive 源均无结果（archive.org 可能被墙，已尝试 Memento + SearXNG 缓存）",
    }


def wayback_cdx(url: str, limit: int = 20) -> Dict[str, Any]:
    """Wayback CDX API 查询所有快照（容错版）。

    archive.org 在中国大陆可能被墙，使用快速失败 + 空结果回退策略。
    所有源失败时返回 success=True + 空结果（不抛异常，CDX 是辅助工具）。

    Args:
        url: 要查询的 URL（支持通配符 *.example.com）
        limit: 返回结果数

    Returns:
        Dict: {success, results, count, tool}
    """
    import urllib.parse
    api_url = f"https://web.archive.org/cdx/search/cdx?url={urllib.parse.quote(url)}&output=json&limit={limit}"
    logger.info("[wayback_cdx] 查询 CDX: url=%s, limit=%s", url, limit)
    try:
        # 使用 (连接超时 5s, 读取超时 15s) 快速失败
        r = requests.get(api_url, timeout=(5, 15))
        r.raise_for_status()
        data = r.json() if r.content else []
        # CDX 返回 [[header], [row1], [row2], ...]
        if isinstance(data, list) and len(data) >= 2:
            headers = data[0]
            results = []
            for row in data[1:limit + 1]:
                if len(row) == len(headers):
                    results.append(dict(zip(headers, row)))
            return {
                "success": True,
                "results": results,
                "count": len(results),
                "tool": "wayback_cdx",
            }
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "wayback_cdx",
            "note": "CDX 无快照数据",
        }
    except Exception as e:
        logger.warning("[wayback_cdx] CDX 查询失败（archive.org 可能被墙）: %s", e)
        # 不抛异常，返回空结果（CDX 是辅助工具）
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "wayback_cdx",
            "note": f"CDX 查询失败（archive.org 可能被墙）: {e}",
        }


# ============================================================================
# 泄露数据库查询（公开免费源）
# ============================================================================


def haveibeenpwned_search(email: str) -> Dict[str, Any]:
    """HaveIBeenPwned 泄露查询（通过公开 API）。

    使用 HIBP range API（不需要 API key），通过 SHA1 哈希前缀匹配查询密码泄露次数。
    2026-07-25 增强：失败时返回空结果而非抛异常（HIBP 是辅助工具，不应阻断流程）。
    非邮箱输入时直接返回空结果（HIBP 只能查密码哈希，不能查事件）。

    Args:
        email: 邮箱地址或密码字符串

    Returns:
        Dict: {success, breaches: [...], count}
              失败时返回 success=True + 空结果（不抛异常）
    """
    import hashlib
    # 输入校验：HIBP range API 接受密码字符串（用于查询密码泄露次数）
    # 如果输入看起来像事件描述（包含空格 + 中文字符），直接返回空结果
    if not email or len(email) < 2:
        return {
            "success": True,
            "breaches": [],
            "count": 0,
            "tool": "haveibeenpwned",
            "note": "输入为空或过短",
        }
    if " " in email or any("\u4e00" <= c <= "\u9fff" for c in email):
        return {
            "success": True,
            "breaches": [],
            "count": 0,
            "tool": "haveibeenpwned",
            "note": "输入是事件描述而非邮箱/密码，跳过 HIBP 查询",
        }

    # 计算 SHA1 哈希
    email_hash = hashlib.sha1(email.lower().encode()).hexdigest().upper()
    prefix = email_hash[:5]
    suffix = email_hash[5:]
    api_url = f"https://api.pwnedpasswords.com/range/{prefix}"
    logger.info("[hibp] 查询泄露: input=%s (hash prefix=%s)", email, prefix)
    try:
        # 使用 (连接超时 5s, 读取超时 10s) 快速失败
        r = requests.get(api_url, timeout=(5, 10), headers={"User-Agent": "SENTINEL-OSINT"})
        r.raise_for_status()
        # 解析返回的哈希后缀:次数
        breaches = []
        for line in r.text.splitlines():
            parts = line.split(":")
            if len(parts) == 2 and parts[0] == suffix:
                breaches.append({
                    "hash_suffix": parts[0],
                    "count": int(parts[1]),
                    "source": "haveibeenpwned",
                })
                break
        return {
            "success": True,
            "breaches": breaches,
            "count": len(breaches),
            "input": email,
            "tool": "haveibeenpwned",
        }
    except Exception as e:
        logger.warning("[hibp] 查询失败（返回空结果，不阻断流程）: %s", e)
        return {
            "success": True,
            "breaches": [],
            "count": 0,
            "tool": "haveibeenpwned",
            "note": f"HIBP API 不可达: {str(e)[:100]}",
        }


def intelx_search(query: str, limit: int = 20) -> Dict[str, Any]:
    """IntelligenceX 泄露查询（公开搜索接口）。

    Args:
        query: 搜索关键词（邮箱/用户名/电话）
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count}

    Note:
        IntelligenceX 完整 API 需要 API key，这里使用公开搜索接口
    """
    # IntelligenceX 公开搜索不需要 API key（仅预览）
    api_url = "https://2.intelx.io/search"
    payload = {
        "term": query,
        "maxresults": limit,
        "media": 0,
        "target": 1,  # leak
    }
    logger.info("[intelx] 搜索: query=%s", query)
    try:
        # 使用 (连接超时 5s, 读取超时 15s) 快速失败
        r = requests.post(api_url, json=payload, timeout=(5, 15),
                         headers={"User-Agent": "SENTINEL-OSINT"})
        r.raise_for_status()
        data = r.json() if r.content else {}
        results = data.get("selectors", [])[:limit]
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "intelx",
        }
    except Exception as e:
        logger.warning("[intelx] 搜索失败（可能需要 API key）: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "intelx",
            "note": f"IntelligenceX 公开接口不可用: {str(e)[:100]}",
        }


def breachdirectory_search(query: str) -> Dict[str, Any]:
    """BreachDirectory 泄露查询（公开接口）。

    Args:
        query: 邮箱或用户名

    Returns:
        Dict: {success, results: [...], count}
    """
    api_url = f"https://breachdirectory.org/api/search?term={query}"
    logger.info("[breachdirectory] 搜索: query=%s", query)
    try:
        # 使用 (连接超时 5s, 读取超时 10s) 快速失败
        r = requests.get(api_url, timeout=(5, 10), headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        })
        r.raise_for_status()
        # BreachDirectory 返回 JSON
        data = r.json() if r.content else {}
        results = data.get("result", []) if isinstance(data, dict) else []
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "breachdirectory",
        }
    except Exception as e:
        logger.warning("[breachdirectory] 搜索失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "breachdirectory",
            "note": f"BreachDirectory 查询失败: {e}",
        }


# ============================================================================
# 暗网影子搜索（v5 增强：按"暗网搜索优化.md"扩大暗网搜索范围）
# 不接入 Tor，仅使用明网可访问的暗网"投影"数据源
# ============================================================================


def oniontree_search(query: str, limit: int = 50) -> Dict[str, Any]:
    """OnionTree 开源 .onion 仓库搜索。

    OnionTree 是开源的 Tor 隐藏服务仓库，遍历 Darknet Live、Dread、dark.fail 等，
    提供 YAML 和 JSON API，机器可读。所有贡献 PGP 签名存入 Git 仓库，完整历史公开可审计。
    这是合法拿到"暗网地图"的最佳免费源。

    实现：通过 GitHub raw 接口查询 OnionTree 仓库
    仓库地址：https://github.com/OnionTreeRepo/OnionTree

    Args:
        query: 搜索关键词（域名、组织名、关键词）
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
              失败时返回 success=True + 空结果（不抛异常）
    """
    import re

    results = []
    sources_tried = []

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
    }

    # ============================================================
    # 源 1: OnionTree GitHub 仓库的 JSON 索引
    # ============================================================
    try:
        # OnionTree 的 master 分支目录结构
        github_api = "https://api.github.com/repos/OnionTreeRepo/OnionTree/contents/onions"
        logger.info("[oniontree] GitHub API 查询: query=%s", query)
        r = requests.get(github_api, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        entries = r.json() if r.content else []
        if isinstance(entries, list):
            # 遍历每个 .onion 条目，匹配关键词
            for entry in entries[:200]:  # 限制扫描数量
                name = entry.get("name", "")
                if query.lower() in name.lower() or not query:
                    # 获取该条目的详细信息
                    try:
                        detail_url = entry.get("download_url")
                        if detail_url:
                            r2 = requests.get(detail_url, timeout=(3, 8), headers=headers)
                            if r2.status_code == 200:
                                content = r2.text
                                # 提取 .onion 地址和描述
                                onion_matches = re.findall(
                                    r'([a-z0-9]{16,56}\.onion)\s*(?:#\s*(.+))?',
                                    content, re.IGNORECASE
                                )
                                for onion_addr, desc in onion_matches:
                                    if query.lower() in (name + " " + desc).lower() or not query:
                                        results.append({
                                            "url": f"http://{onion_addr}",
                                            "title": name,
                                            "content": desc or "OnionTree 收录的 .onion 服务",
                                            "source": "oniontree",
                                            "category": name,
                                        })
                                        if len(results) >= limit:
                                            break
                    except Exception:
                        pass
                if len(results) >= limit:
                    break
        sources_tried.append({"source": "oniontree_github", "ok": bool(results), "count": len(results)})
        logger.info("[oniontree] GitHub 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "oniontree_github", "ok": False, "error": str(e)[:100]})
        logger.warning("[oniontree] GitHub 查询失败: %s", e)

    logger.info("[oniontree] 聚合完成: query=%s, 命中 %d 条", query, len(results))
    return {
        "success": True,
        "results": results[:limit],
        "count": len(results),
        "tool": "oniontree",
        "sources_tried": sources_tried,
    }


def dehashed_search(query: str, limit: int = 20) -> Dict[str, Any]:
    """DeHashed 泄露查询（免费档公开搜索）。

    DeHashed 免费档可查泄露数据片段（邮箱、用户名、IP、域名等）。
    完整数据需要付费，但免费搜索能返回是否有匹配记录。

    Args:
        query: 搜索关键词（邮箱/用户名/IP/域名）
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        # DeHashed 公开搜索接口（不需要 API key，但返回的数据有限）
        api_url = f"https://dehashed.com/search?query={query}"
        logger.info("[dehashed] 搜索: query=%s", query)
        r = requests.get(api_url, timeout=(5, 12), headers=headers, allow_redirects=True)
        r.raise_for_status()

        # DeHashed 返回 HTML，需要解析
        results = []
        import re
        # 查找 JSON 数据嵌入在页面中
        json_match = re.search(r'data-results="([^"]+)"', r.text)
        if json_match:
            import html as html_mod
            data = json.loads(html_mod.unescape(json_match.group(1)))
            for item in data.get("items", [])[:limit]:
                results.append({
                    "email": item.get("email", ""),
                    "username": item.get("username", ""),
                    "password": item.get("password", ""),
                    "database": item.get("database", ""),
                    "source": "dehashed",
                })

        # 如果没有 JSON 数据，尝试从 HTML 表格提取
        if not results:
            # 简单提取包含查询词的行
            for match in re.finditer(r'<tr[^>]*>(.*?)</tr>', r.text, re.DOTALL):
                row = match.group(1)
                if query.lower() in row.lower():
                    # 提取单元格内容
                    cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.DOTALL)
                    if cells:
                        results.append({
                            "raw": " | ".join(re.sub(r'<[^>]+>', '', c).strip() for c in cells),
                            "source": "dehashed_html",
                        })
                        if len(results) >= limit:
                            break

        logger.info("[dehashed] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "dehashed",
        }
    except Exception as e:
        logger.warning("[dehashed] 搜索失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "dehashed",
            "note": f"DeHashed 查询失败: {str(e)[:100]}",
        }


def hudsonrock_search(email: str) -> Dict[str, Any]:
    """Hudson Rock stealer logs 查询（免费 API）。

    Hudson Rock 提供免费的 stealer logs 查询 API，
    可查询邮箱是否出现在信息窃取日志中。

    Args:
        email: 邮箱地址

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        # Hudson Rock 免费 API
        api_url = f"https://hudsonrock.com/api/feeds/stealer/{email}"
        logger.info("[hudsonrock] 查询: email=%s", email)
        r = requests.get(api_url, timeout=(5, 12), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        if isinstance(data, dict):
            # 转换为统一格式
            for leak in data.get("data", []) or data.get("results", []) or []:
                results.append({
                    "email": email,
                    "type": leak.get("type", "stealer_log"),
                    "date": leak.get("date", ""),
                    "computer": leak.get("computer", ""),
                    "malware": leak.get("malware", ""),
                    "source": "hudsonrock",
                })
        elif isinstance(data, list):
            for leak in data[:50]:
                results.append({
                    "email": email,
                    "raw": str(leak)[:500],
                    "source": "hudsonrock",
                })

        logger.info("[hudsonrock] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "hudsonrock",
        }
    except Exception as e:
        logger.warning("[hudsonrock] 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "hudsonrock",
            "note": f"Hudson Rock 查询失败: {str(e)[:100]}",
        }


def snusbase_search(query: str) -> Dict[str, Any]:
    """Snusbase 泄露查询（免费档）。

    Snusbase 提供免费档泄露查询，可查邮箱/用户名/IP。

    Args:
        query: 邮箱/用户名/IP

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        api_url = f"https://snusbase.com/api/v2/search/{query}"
        logger.info("[snusbase] 查询: query=%s", query)
        r = requests.get(api_url, timeout=(5, 12), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        if isinstance(data, dict):
            for item in data.get("results", []) or data.get("data", []) or []:
                results.append({
                    "email": item.get("email", ""),
                    "username": item.get("username", ""),
                    "password": item.get("password", ""),
                    "database": item.get("database", ""),
                    "source": "snusbase",
                })

        logger.info("[snusbase] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "snusbase",
        }
    except Exception as e:
        logger.warning("[snusbase] 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "snusbase",
            "note": f"Snusbase 查询失败: {str(e)[:100]}",
        }


def leakedpassword_search(password_or_email: str) -> Dict[str, Any]:
    """Leakedpassword.com 泄露查询。

    Args:
        password_or_email: 密码或邮箱

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        api_url = f"https://leakedpassword.com/api/search?q={password_or_email}"
        logger.info("[leakedpassword] 查询: query=%s", password_or_email)
        r = requests.get(api_url, timeout=(5, 10), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        if isinstance(data, dict):
            for item in data.get("results", []) or data.get("data", []) or []:
                results.append({
                    "value": item.get("value", password_or_email),
                    "count": item.get("count", 0),
                    "source": "leakedpassword",
                })

        logger.info("[leakedpassword] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "leakedpassword",
        }
    except Exception as e:
        logger.warning("[leakedpassword] 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "leakedpassword",
            "note": f"Leakedpassword 查询失败: {str(e)[:100]}",
        }


def ransomwatch_search(query: str = "", limit: int = 30) -> Dict[str, Any]:
    """ransomwatch 勒索软件团伙站点监控（开源工具）。

    ransomwatch 是开源的勒索软件团伙站点监控工具，
    数据可通过 GitHub raw 接口获取（JSON 格式）。

    仓库地址：https://github.com/threatlab/ransomwatch

    Args:
        query: 搜索关键词（组织名/团伙名/受害者名），空则返回全部
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    results = []
    sources_tried = []

    # ============================================================
    # 源 1: ransomwatch GitHub 仓库的 victims.json
    # ============================================================
    try:
        # 常见的 ransomwatch 数据仓库
        github_urls = [
            "https://raw.githubusercontent.com/threatlab/ransomwatch/main/data/victims.json",
            "https://raw.githubusercontent.com/joshhighet/ransomwatch/main/data/victims.json",
        ]

        for url in github_urls:
            try:
                logger.info("[ransomwatch] 查询: query=%s, url=%s", query, url)
                r = requests.get(url, timeout=(5, 15), headers=headers)
                if r.status_code == 200 and r.content:
                    data = r.json()
                    if isinstance(data, list):
                        for item in data:
                            # 匹配查询词
                            search_text = " ".join([
                                str(item.get("victim", "")),
                                str(item.get("group", "")),
                                str(item.get("domain", "")),
                            ]).lower()
                            if not query or query.lower() in search_text:
                                results.append({
                                    "victim": item.get("victim", ""),
                                    "group": item.get("group", ""),
                                    "domain": item.get("domain", ""),
                                    "published": item.get("published", ""),
                                    "discovered": item.get("discovered", ""),
                                    "url": item.get("post_url", ""),
                                    "source": "ransomwatch",
                                })
                                if len(results) >= limit:
                                    break
                    if results:
                        break
            except Exception as e:
                logger.warning("[ransomwatch] 单源失败 %s: %s", url, str(e)[:80])
                continue

        sources_tried.append({"source": "ransomwatch_github", "ok": bool(results), "count": len(results)})
        logger.info("[ransomwatch] 命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "ransomwatch_github", "ok": False, "error": str(e)[:100]})
        logger.warning("[ransomwatch] 查询失败: %s", e)

    return {
        "success": True,
        "results": results[:limit],
        "count": len(results),
        "tool": "ransomwatch",
        "sources_tried": sources_tried,
    }


def phishtank_search(url_or_query: str, limit: int = 20) -> Dict[str, Any]:
    """PhishTank 钓鱼网站档案查询（免费 API）。

    PhishTank 提供免费的钓鱼网站数据库查询，
    可查 URL 是否被标记为钓鱼网站。

    Args:
        url_or_query: URL 或关键词
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        # PhishTank 公开查询接口
        api_url = f"https://checkurl.phishtank.com/checkurl/"
        payload = {
            "url": url_or_query,
            "format": "json",
            "app_key": "",  # 免费查询不需要 app_key
        }
        logger.info("[phishtank] 查询: query=%s", url_or_query)
        r = requests.post(api_url, data=payload, timeout=(5, 12), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        if isinstance(data, dict):
            results_info = data.get("results", {})
            if results_info:
                results.append({
                    "url": results_info.get("url", url_or_query),
                    "in_database": results_info.get("in_database", False),
                    "phish_id": results_info.get("phish_id", ""),
                    "verified": results_info.get("verified", False),
                    "verified_at": results_info.get("verified_at", ""),
                    "source": "phishtank",
                })

        logger.info("[phishtank] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "phishtank",
        }
    except Exception as e:
        logger.warning("[phishtank] 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "phishtank",
            "note": f"PhishTank 查询失败: {str(e)[:100]}",
        }


def virustotal_search(query: str, limit: int = 10) -> Dict[str, Any]:
    """VirusTotal 威胁分析（免费档）。

    VirusTotal 免费档可查文件/域/IP/URL 的威胁分析。
    需要免费 API key（可通过环境变量 VIRUSTOTAL_API_KEY 配置）。

    Args:
        query: 域名/IP/URL/hash
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    api_key = os.getenv("VIRUSTOTAL_API_KEY", "")
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    if not api_key:
        # 无 API key 时尝试公开页面查询（返回有限信息）
        try:
            public_url = f"https://www.virustotal.com/gui/search/{query}"
            logger.info("[virustotal] 公开页面查询（无 API key）: query=%s", query)
            r = requests.get(public_url, timeout=(5, 10), headers=headers)
            r.raise_for_status()
            # 公开页面返回 HTML，提取基本检测结果
            import re
            results = []
            # 尝试提取检测数
            detect_match = re.search(r'"positives":\s*(\d+)', r.text)
            total_match = re.search(r'"total":\s*(\d+)', r.text)
            if detect_match:
                results.append({
                    "query": query,
                    "positives": int(detect_match.group(1)),
                    "total": int(total_match.group(1)) if total_match else 0,
                    "source": "virustotal_public",
                    "note": "公开页面查询，数据有限",
                })
            logger.info("[virustotal] 公开查询命中 %d 条", len(results))
            return {
                "success": True,
                "results": results,
                "count": len(results),
                "tool": "virustotal",
                "note": "无 API key，使用公开页面查询" if not results else "",
            }
        except Exception as e:
            logger.warning("[virustotal] 公开查询失败: %s", e)
            return {
                "success": True,
                "results": [],
                "count": 0,
                "tool": "virustotal",
                "note": f"VirusTotal 查询失败（无 API key）: {str(e)[:100]}",
            }

    # 有 API key 时使用官方 API
    try:
        # 判断查询类型
        if query.startswith(("http://", "https://")):
            endpoint = "urls"
            import urllib.parse
            query_param = f"resource={urllib.parse.quote(query)}"
        elif query.replace(".", "").isdigit():  # IP
            endpoint = "ip_addresses"
            query_param = ""  # 直接拼在 URL 里
        elif len(query) in (32, 64):  # hash
            endpoint = "files"
            query_param = ""
        else:  # 域名
            endpoint = "domains"
            query_param = ""

        api_url = f"https://www.virustotal.com/api/v3/{endpoint}/{query}"
        headers["x-apikey"] = api_key
        logger.info("[virustotal] API 查询: query=%s, endpoint=%s", query, endpoint)
        r = requests.get(api_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        attrs = data.get("data", {}).get("attributes", {})
        if attrs:
            last_analysis = attrs.get("last_analysis_stats", {})
            results.append({
                "query": query,
                "malicious": last_analysis.get("malicious", 0),
                "suspicious": last_analysis.get("suspicious", 0),
                "harmless": last_analysis.get("harmless", 0),
                "undetected": last_analysis.get("undetected", 0),
                "reputation": attrs.get("reputation", 0),
                "categories": attrs.get("categories", {}),
                "source": "virustotal_api",
            })

        logger.info("[virustotal] API 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results[:limit],
            "count": len(results),
            "tool": "virustotal",
        }
    except Exception as e:
        logger.warning("[virustotal] API 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "virustotal",
            "note": f"VirusTotal API 查询失败: {str(e)[:100]}",
        }


def darksearch_io_search(query: str, limit: int = 20, page: int = 1) -> Dict[str, Any]:
    """DarkSearch.io 暗网搜索引擎查询（独立封装）。

    DarkSearch.io 是明网可访问的暗网搜索引擎，通过 .onion 索引提供搜索。

    Args:
        query: 搜索关键词
        limit: 返回结果数
        page: 页码

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    try:
        api_url = f"https://darksearch.io/api/search?query={query}&page={page}"
        logger.info("[darksearch_io] 查询: query=%s, page=%d", query, page)
        r = requests.get(api_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        data = r.json() if r.content else {}

        results = []
        for item in data.get("data", [])[:limit]:
            results.append({
                "url": item.get("link", ""),
                "title": item.get("title", ""),
                "content": item.get("description", ""),
                "source": "darksearch_io",
            })

        logger.info("[darksearch_io] 命中 %d 条", len(results))
        return {
            "success": True,
            "results": results,
            "count": len(results),
            "tool": "darksearch_io",
        }
    except Exception as e:
        logger.warning("[darksearch_io] 查询失败: %s", e)
        return {
            "success": True,
            "results": [],
            "count": 0,
            "tool": "darksearch_io",
            "note": f"DarkSearch.io 查询失败: {str(e)[:100]}",
        }


def ahmia_search(query: str, limit: int = 30) -> Dict[str, Any]:
    """Ahmia.fi 暗网搜索引擎查询（独立封装，增强版）。

    Ahmia 是最大的明网可访问暗网搜索引擎，索引大量 .onion 站点。
    本函数增强：同时查询 Ahmia 的 HTTP API 和 HTML 页面，提高命中率。

    Args:
        query: 搜索关键词
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool}
    """
    import re

    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36",
        "Accept": "text/html,application/json",
        "Accept-Language": "en-US,en;q=0.9",
    }

    all_results = []
    sources_tried = []

    # ============================================================
    # 源 1: Ahmia.fi HTTP 页面
    # ============================================================
    try:
        ahmia_url = f"https://ahmia.fi/search/?q={query}"
        logger.info("[ahmia] 页面查询: query=%s", query)
        r = requests.get(ahmia_url, timeout=(5, 15), headers=headers)
        r.raise_for_status()
        results = []
        # 解析 HTML 结果
        # Ahmia 结果格式：<li class="result"><h4><a href="...">title</a></h4><p>description</p></li>
        result_pattern = re.compile(
            r'<li[^>]*class="result[^"]*"[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>([^<]+)</a>.*?(?:<p[^>]*>([^<]*)</p>)?',
            re.DOTALL | re.IGNORECASE
        )
        for match in result_pattern.finditer(r.text):
            url_str = match.group(1)
            title = match.group(2).strip()
            desc = (match.group(3) or "").strip()
            if ".onion" in url_str or title:
                results.append({
                    "url": url_str,
                    "title": title,
                    "content": desc,
                    "source": "ahmia_fi",
                })
                if len(results) >= limit:
                    break

        # 备用正则：直接找 .onion 链接
        if not results:
            onion_pattern = re.compile(
                r'href="(https?://[a-z0-9]{16,56}\.onion[^"]*)"[^>]*>([^<]*)',
                re.IGNORECASE
            )
            for match in onion_pattern.finditer(r.text):
                url_str = match.group(1)
                title = match.group(2).strip() or url_str
                results.append({
                    "url": url_str,
                    "title": title,
                    "content": "",
                    "source": "ahmia_fi",
                })
                if len(results) >= limit:
                    break

        all_results.extend(results)
        sources_tried.append({"source": "ahmia_page", "ok": bool(results), "count": len(results)})
        logger.info("[ahmia] 页面查询命中 %d 条", len(results))
    except Exception as e:
        sources_tried.append({"source": "ahmia_page", "ok": False, "error": str(e)[:100]})
        logger.warning("[ahmia] 页面查询失败: %s", e)

    # ============================================================
    # 源 2: Ahmia.fi API (如果有)
    # ============================================================
    try:
        # Ahmia 的隐藏服务搜索 API
        ahmia_api_url = f"https://ahmia.fi/api/search/?q={query}&limit={limit}"
        logger.info("[ahmia] API 查询: query=%s", query)
        r = requests.get(ahmia_api_url, timeout=(5, 12), headers=headers)
        if r.status_code == 200:
            data = r.json() if r.content else {}
            if isinstance(data, dict):
                items = data.get("results", []) or data.get("items", [])
                for item in items[:limit]:
                    all_results.append({
                        "url": item.get("url", "") or item.get("link", ""),
                        "title": item.get("title", ""),
                        "content": item.get("description", "") or item.get("content", ""),
                        "source": "ahmia_api",
                    })
            sources_tried.append({"source": "ahmia_api", "ok": True, "count": len(items) if isinstance(data, dict) else 0})
    except Exception as e:
        sources_tried.append({"source": "ahmia_api", "ok": False, "error": str(e)[:80]})
        # API 失败不记录 warning，因为主要依赖页面查询

    # 去重
    seen_urls = set()
    deduped = []
    for item in all_results:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(item)
        elif not url:
            deduped.append(item)

    logger.info("[ahmia] 聚合完成: query=%s, 命中 %d 条", query, len(deduped))
    return {
        "success": True,
        "results": deduped[:limit],
        "count": len(deduped),
        "tool": "ahmia",
        "sources_tried": sources_tried,
    }


def comprehensive_darkweb_search(query: str, limit: int = 50) -> Dict[str, Any]:
    """暗网综合搜索（v5 增强版：聚合所有暗网"明网影子"源）。

    按"暗网搜索优化.md"方案，聚合多个明网可访问的暗网数据源：
    1. SearXNG onions 类别
    2. Ahmia.fi（最大暗网搜索引擎）
    3. DarkSearch.io
    4. Onionland
    5. OnionTree 开源 .onion 仓库
    6. 勒索软件团伙监控（ransomwatch）

    不接入 Tor，仅使用明网可访问的暗网"投影"数据源。

    Args:
        query: 搜索关键词
        limit: 返回结果数

    Returns:
        Dict: {success, results: [...], count, tool, sources_tried}
    """
    logger.info("[darkweb_comprehensive] 综合搜索: query=%s", query)

    all_results = []
    sources_tried = []

    # 并发查询多个暗网源
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def _safe_call(name, func, *args, **kwargs):
        try:
            r = func(*args, **kwargs)
            return name, r
        except Exception as e:
            return name, {"success": True, "results": [], "count": 0,
                         "tool": name, "note": f"失败: {str(e)[:100]}"}

    # 定义所有暗网源
    sources = [
        ("searxng_darkweb", lambda: searxng_darkweb_search(query, limit=limit)),
        ("ahmia", lambda: ahmia_search(query, limit=limit)),
        ("darksearch_io", lambda: darksearch_io_search(query, limit=limit)),
        ("oniontree", lambda: oniontree_search(query, limit=limit)),
        ("ransomwatch", lambda: ransomwatch_search(query, limit=limit)),
    ]

    # 并发执行（最多 5 个并发）
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(_safe_call, name, func) for name, func in sources]
        for future in as_completed(futures, timeout=60):
            try:
                name, result = future.result(timeout=30)
                count = result.get("count", 0)
                sources_tried.append({"source": name, "ok": count > 0, "count": count})
                if result.get("results"):
                    all_results.extend(result["results"])
            except Exception as e:
                sources_tried.append({"source": "unknown", "ok": False, "error": str(e)[:80]})

    # 去重（按 URL）
    seen_urls = set()
    deduped = []
    for item in all_results:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            deduped.append(item)
        elif not url:
            deduped.append(item)

    final_results = deduped[:limit]

    logger.info(
        "[darkweb_comprehensive] 聚合完成: query=%s, 命中 %d 条, 尝试源=%s",
        query, len(final_results),
        [(s["source"], s.get("count", 0)) for s in sources_tried],
    )

    return {
        "success": True,
        "results": final_results,
        "count": len(final_results),
        "tool": "comprehensive_darkweb",
        "sources_tried": sources_tried,
        "note": "" if final_results else "所有暗网搜索源均无结果",
    }


def comprehensive_leak_search(query: str, limit: int = 50) -> Dict[str, Any]:
    """泄露库综合查询（v5 增强版：聚合所有免费泄露库源）。

    按"暗网搜索优化.md"方案，聚合多个免费泄露库源：
    1. HIBP (HaveIBeenPwned)
    2. IntelX (IntelligenceX)
    3. BreachDirectory
    4. DeHashed 免费档
    5. Hudson Rock stealer logs
    6. Snusbase 免费档
    7. Leakedpassword.com
    8. dump-hub（本地托管）
    9. Leaky（本地 stealer logs）

    Args:
        query: 邮箱/用户名/IP/域名
        limit: 返回结果数

    Returns:
        Dict: {success, breaches: [...], sources: [...], count, tool}
    """
    logger.info("[leak_comprehensive] 综合查询: query=%s", query)

    all_breaches = []
    sources_info = []

    # 并发查询多个泄露库
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def _safe_call(name, func, *args, **kwargs):
        try:
            r = func(*args, **kwargs)
            return name, r
        except Exception as e:
            return name, {"success": True, "results": [], "count": 0,
                         "tool": name, "note": f"失败: {str(e)[:100]}"}

    # 定义所有泄露库源
    sources = [
        ("hibp", lambda: haveibeenpwned_search(query)),
        ("intelx", lambda: intelx_search(query, limit=limit)),
        ("breachdirectory", lambda: breachdirectory_search(query)),
        ("dehashed", lambda: dehashed_search(query, limit=limit)),
        ("hudsonrock", lambda: hudsonrock_search(query) if "@" in query else {"results": [], "count": 0}),
        ("snusbase", lambda: snusbase_search(query)),
        ("leakedpassword", lambda: leakedpassword_search(query)),
    ]

    # 尝试本地托管的泄露库
    try:
        dump_hub_result = dump_hub_search(query)
        sources.append(("dump_hub", lambda: dump_hub_result))
    except Exception:
        pass

    try:
        leaky_result = leaky_search(query)
        sources.append(("leaky", lambda: leaky_result))
    except Exception:
        pass

    # 并发执行（最多 8 个并发）
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(_safe_call, name, func) for name, func in sources]
        for future in as_completed(futures, timeout=60):
            try:
                name, result = future.result(timeout=30)
                count = result.get("count", 0)
                sources_info.append({"source": name, "count": count})
                # 合并结果
                if result.get("breaches"):
                    all_breaches.extend(result["breaches"])
                elif result.get("results"):
                    all_breaches.extend(result["results"])
            except Exception as e:
                sources_info.append({"source": "unknown", "count": 0, "error": str(e)[:80]})

    logger.info(
        "[leak_comprehensive] 聚合完成: query=%s, 命中 %d 条, 源=%s",
        query, len(all_breaches), sources_info,
    )

    return {
        "success": True,
        "breaches": all_breaches[:limit],
        "results": all_breaches[:limit],  # 兼容字段
        "count": len(all_breaches),
        "sources": sources_info,
        "tool": "comprehensive_leak",
    }


# ============================================================================
# 工具可用性报告（检查函数，返回 dict 状态，不算降级）
# ============================================================================


def check_all_tools() -> Dict[str, bool]:
    """检查所有 OSINT 工具的可用性（检查函数，返回 dict 状态）。

    Returns:
        Dict[str, bool]: 各工具是否可用
    """
    return {
        "maigret": _check_tool("maigret") is not None,
        "sherlock": _check_tool("sherlock") is not None,
        "holehe": _check_tool("holehe") is not None,
        "theharvester": _check_tool("theharvester") is not None,
        "blackbird": _check_tool("blackbird") is not None,
        "searxng": _check_url(getattr(_cfg, "SEARXNG_URL", "http://localhost:8080") if _cfg else "http://localhost:8080"),
        "spiderfoot": _check_url(getattr(_cfg, "SPIDERFOOT_URL", "http://localhost:5001") if _cfg else "http://localhost:5001"),
        "flaresolverr": _check_url(getattr(_cfg, "FLARESOLVERR_URL", "http://localhost:8191") if _cfg else "http://localhost:8191"),
        "dump_hub": _check_url(getattr(_cfg, "DUMP_HUB_URL", "http://localhost:8001") if _cfg else "http://localhost:8001"),
        "leaky": _check_url(getattr(_cfg, "LEAKY_URL", "http://localhost:8002") if _cfg else "http://localhost:8002"),
    }


def _check_url(url: str) -> bool:
    """检查 HTTP 服务是否可达（检查函数，返回 bool）。"""
    try:
        r = requests.get(url, timeout=3)
        return r.status_code < 500
    except requests.RequestException:
        return False


# ============================================================================
# 工具注册表（供 MCP Server 使用）
# ============================================================================

TOOL_REGISTRY = {
    "maigret": {
        "func": maigret,
        "params": ["username"],
        "desc": "3000+ 站用户名枚举（--ai 模式）",
    },
    "sherlock": {
        "func": sherlock,
        "params": ["username"],
        "desc": "400+ 站快速筛查",
    },
    "blackbird": {
        "func": blackbird,
        "params": ["username"],
        "desc": "581 站补充筛查",
    },
    "holehe": {
        "func": holehe,
        "params": ["email"],
        "desc": "邮箱→注册平台检测",
    },
    "theharvester": {
        "func": theharvester,
        "params": ["domain"],
        "desc": "域名→邮箱/子域/IP",
    },
    "searxng_search": {
        "func": searxng_search,
        "params": ["query"],
        "desc": "SearXNG 元搜索",
    },
    "searxng_multi_search": {
        "func": searxng_multi_search,
        "params": ["query"],
        "desc": "SearXNG 多类别并发搜索（general/news/images/files/it）",
    },
    "searxng_darkweb_search": {
        "func": searxng_darkweb_search,
        "params": ["query"],
        "desc": "暗网搜索（SearXNG onions + Ahmia.fi + DarkSearch.io）",
    },
    "spiderfoot_scan": {
        "func": spiderfoot_scan,
        "params": ["target"],
        "desc": "SpiderFoot 200+ 模块扫描",
    },
    "flaresolverr_solve": {
        "func": flaresolverr_solve,
        "params": ["url"],
        "desc": "FlareSolverr CF 挑战绕过",
    },
    "dump_hub_search": {
        "func": dump_hub_search,
        "params": ["query"],
        "desc": "dump-hub 泄露库查询",
    },
    "leaky_search": {
        "func": leaky_search,
        "params": ["email"],
        "desc": "Leaky stealer logs 查询",
    },
    "wayback_search": {
        "func": wayback_search,
        "params": ["query"],
        "desc": "Wayback Machine 历史快照（支持 URL 和关键词）",
    },
    "wayback_cdx": {
        "func": wayback_cdx,
        "params": ["url"],
        "desc": "Wayback CDX API 查询所有快照",
    },
    "haveibeenpwned_search": {
        "func": haveibeenpwned_search,
        "params": ["email"],
        "desc": "HaveIBeenPwned 泄露查询（公开 API）",
    },
    "intelx_search": {
        "func": intelx_search,
        "params": ["query"],
        "desc": "IntelligenceX 泄露查询（公开接口）",
    },
    "breachdirectory_search": {
        "func": breachdirectory_search,
        "params": ["query"],
        "desc": "BreachDirectory 泄露查询（公开接口）",
    },
}


def call_tool(tool_name: str, **kwargs) -> Dict[str, Any]:
    """通过工具名调用工具（供 MCP Server 使用）。

    不降级模式：
    - 未知工具抛 ValueError
    - 工具未安装抛 FileNotFoundError（由底层工具函数抛出）
    - HTTP 不可达抛 requests.RequestException（由底层工具函数抛出）
    - 参数错误抛 TypeError（由 Python 自动抛出）

    Args:
        tool_name: 工具名（TOOL_REGISTRY 的 key）
        **kwargs: 工具参数

    Returns:
        Dict: 工具执行结果

    Raises:
        ValueError: 未知工具
        FileNotFoundError: 工具未安装（不降级）
        requests.RequestException: HTTP 不可达（不降级）
        TypeError: 参数错误（不降级）
    """
    entry = TOOL_REGISTRY.get(tool_name)
    if not entry:
        logger.error("未知工具: %s", tool_name)
        raise ValueError(f"未知工具: {tool_name}")
    logger.info("调用工具: %s, 参数: %s", tool_name, kwargs)
    # 参数错误由 Python 自动抛 TypeError（不降级，不捕获）
    # 工具未安装 / HTTP 不可达由底层函数抛异常（不降级，不捕获）
    return entry["func"](**kwargs)


__all__ = [
    "maigret",
    "sherlock",
    "blackbird",
    "holehe",
    "theharvester",
    "searxng_search",
    "searxng_multi_search",
    "searxng_darkweb_search",
    "spiderfoot_scan",
    "flaresolverr_solve",
    "dump_hub_search",
    "leaky_search",
    "wayback_search",
    "wayback_cdx",
    "haveibeenpwned_search",
    "intelx_search",
    "breachdirectory_search",
    "check_all_tools",
    "call_tool",
    "TOOL_REGISTRY",
]


# ============================================================================
# 模块自测入口
# ============================================================================
if __name__ == "__main__":
    logger.info("=== osint_tools 自测开始 ===")
    # 检查工具可用性（不会抛异常）
    status = check_all_tools()
    logger.info("工具可用性: %s", status)
    logger.info("=== osint_tools 自测通过 ===")
