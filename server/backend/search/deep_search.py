"""深度搜索编排模块（增强版）

由主模型（qwen3.6）调用 deep_search 工具时，本模块接管：
  1. 复用主模型（qwen3.6）进行搜索编排（无需额外加载 gemma-search）
  2. 通过独立 messages 数组实现上下文隔离，不与主对话共享历史
  3. 模型通过工具调用循环执行多次 web_search（最多 64 条/次）
  4. 每次搜索排除本轮已搜过的 URL（不重复）
  5. 模型可调用 fetch_url 读取目标网页正文，验证信息准确性
  6. 模型判断信息是否充分、来源是否可靠后，写一份精炼结构化报告
  7. 返回精炼报告给主模型（永远不会返回原始网页堆砌）

上下文隔离机制：
  - deep_search 调用 LM Studio 时使用全新的 messages 数组
  - 只包含本模块构造的 system + user 消息和工具调用历史
  - 与主对话（/chat/action）的 messages 完全独立
  - 主模型在主对话中看到的是 deep_search 返回的最终精炼报告
"""
import json
import re
import time
import urllib.request
import urllib.error
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse, urljoin

import config as cfg
from safety import get_logger
from .searxng_client import get_searxng_client

logger = get_logger("search.deep_search")

# ============================================
# 工具定义（OpenAI function 格式，供模型调用）
# ============================================
_WEB_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": (
            "通过 SearXNG 联网搜索引擎查询互联网实时信息。"
            "本工具会聚合多个搜索引擎（Bing、百度、DuckDuckGo 等）的结果，"
            "并自动去重、过滤低质量来源、按相关度排序。"
            "已搜过的 URL 会被自动排除，不会重复返回。"
            "\n\n"
            "### 查询关键词写法（决定搜索准确率的关键）"
            "\n"
            "不要用自然语言原句搜索！要把问题改写成短关键词：\n"
            '- 错误：q="2026年最好的开源向量数据库有哪些"\n'
            '- 正确：q="best open source vector database 2026"\n'
            '- 错误：q="NVIDIA RTX 5090的官方建议售价是多少"\n'
            '- 正确：q="RTX 5090 MSRP price official"\n'
            "\n"
            "搜索技巧：\n"
            "- 用不同的关键词多次调用，从多角度收集信息\n"
            "- 必要时使用英文关键词搜索国际资料（英文结果通常更丰富）\n"
            "- 使用 site: 语法限定权威来源（如 site:nvidia.com RTX 5090）\n"
            "- 可指定 categories 和 time_range 缩小范围\n"
            "- max_results 建议 8-12 条，够用即可，不要贪多\n"
            "\n"
            "返回：标题、URL、摘要片段、来源引擎、相关度评分、可信度评级。"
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
                    "description": (
                        "搜索类别，默认 general。按场景选择：\n"
                        "- general：通用搜索\n"
                        "- news：新闻资讯（最新动态优先）\n"
                        "- it：IT/技术文档\n"
                        "- science：学术论文\n"
                        "- images：图片搜索\n"
                        "- files：文件搜索"
                    ),
                    "default": "general",
                },
                "language": {
                    "type": "string",
                    "description": "搜索语言代码，如 zh-CN（中文）、en（英文）、ja（日文）",
                    "default": "zh-CN",
                },
                "time_range": {
                    "type": "string",
                    "enum": ["", "day", "month", "year"],
                    "description": "时间范围过滤：空（不限）、day（一天内）、month（一个月内）、year（一年内）。搜最新资讯用 day 或 month",
                    "default": "",
                },
                "max_results": {
                    "type": "integer",
                    "description": "返回结果最大条数（1-64），默认 12。建议 8-12 条，够用即可",
                    "default": 12,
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
    },
}

_FETCH_URL_TOOL = {
    "type": "function",
    "function": {
        "name": "fetch_url",
        "description": (
            "打开指定网页并提取正文内容，用于验证搜索摘要、获取精确数据。"
            "\n\n"
            "使用时机：\n"
            "- 某个搜索结果的标题/摘要看起来高度相关，需要确认正文细节\n"
            "- 需要获取具体数据（价格、规格、参数、日期、引用原文）\n"
            "- 需要判断网页内容是否权威、准确、最新\n"
            "\n"
            "注意：\n"
            "- 每次调用会消耗时间，优先读取最相关、最权威的 1-3 个页面\n"
            "- 如果网页打开失败或内容无关，请在报告中说明\n"
            "- 返回的是提取后的文本，不是原始 HTML"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要读取的网页 URL",
                },
                "max_length": {
                    "type": "integer",
                    "description": "最大返回字符数（500-12000），默认 6000",
                    "default": 6000,
                },
            },
            "required": ["url"],
        },
    },
}

_FINISH_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "finish_search",
        "description": (
            "当已收集到足够可靠信息时调用此工具结束搜索，并提交最终报告。"
            "报告必须是提炼后的精确信息，而不是原始网页堆砌。"
            "\n\n"
            "报告要求：\n"
            "1. 直接回答用户的问题，不要绕弯子\n"
            "2. 关键信息点必须标注来源 URL\n"
            "3. 数据、规格、价格等必须写明具体数值和单位\n"
            "4. 如果不同来源有冲突，列出不同观点并说明哪个更可靠\n"
            "5. 若信息不足，明确说明\"未能确认\"的部分\n"
            "6. 控制长度：复杂问题 800-2000 字，简单问题 300-800 字\n"
            "7. 使用 Markdown 格式，分条清晰"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "report": {
                    "type": "string",
                    "description": "最终精炼报告，Markdown 文本，必须直接回答查询",
                },
                "summary": {
                    "type": "string",
                    "description": "一句话摘要，让主模型快速判断报告内容",
                },
                "confidence": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "对报告准确性的整体置信度：high（来源权威一致）、medium（基本可信但有少量不确定）、low（信息不足或存在冲突）",
                },
            },
            "required": ["report", "summary", "confidence"],
        },
    },
}


# ============================================
# 系统提示词
# ============================================
_SYSTEM_PROMPT = """你是一名严谨的网络搜索研究员，专门为 AI 主模型完成深度信息检索任务。
你的唯一目标是把原始搜索结果**提炼成精确、可靠、可直接回答用户问题的信息**，再提交给主模型。
你返回的绝不能是原始网页堆砌，而必须是经过你理解、验证、整合后的结构化报告。

## 核心工作流程（必须遵守）

### 第 1 步：拆解查询 + 关键词改写（决定搜索准确率的关键）
- 明确用户真正想问什么：是查事实、查数据、查原因、查最新动态，还是比较多个选项？
- 列出回答该问题需要确认的关键信息点（信息点清单）。
- **把每个信息点改写成搜索友好的短关键词**，不要用自然语言原句：
  - 用户问 "2026年最好的开源向量数据库有哪些" → 搜索 `best open source vector database 2026`
  - 用户问 "NVIDIA RTX 5090的官方建议售价是多少" → 搜索 `RTX 5090 MSRP price official`
  - 用户问 "Python asyncio 怎么并发执行多个任务" → 搜索 `python asyncio concurrent tasks`
- 为每个信息点规划 2-3 个不同角度的搜索关键词（中文 + 英文 + site:权威域名）。

### 第 2 步：搜索（web_search）
- 每次搜索只返回 8-12 条高质量结果即可，不要贪多。
- **多角度搜索**：
  - 中文关键词搜一遍（了解中文信息）
  - 英文关键词搜一遍（获取更全面的国际资料）
  - site:权威域名 搜一遍（如 site:nvidia.com RTX 5090、site:github.com asyncio）
  - 不同角度换词搜一遍（如同义词、缩写、行业术语）
- **最新资讯**优先用 time_range="day" 或 "month"。
- **技术文档**用 categories="it"，**学术论文**用 categories="science"。
- 搜索关键词要具体，避免泛泛而搜。

### 第 3 步：评估搜索结果（这是决定准确率的关键）
每次搜索后，你必须对返回的每条结果做严格判断：
- **高相关且可信**：标题/摘要直接命中问题，来源权威（官网、知名媒体、学术、大型社区高赞）。→ 优先 fetch_url 精读。
- **可能相关**：标题/摘要看起来有用但不确定。→ 可打开验证，最多 1-2 个。
- **低相关/不可信**：标题党、广告、内容农场、论坛水贴、明显过时、主题跑偏。→ 直接忽略，不要在报告中使用。

判断来源可信度：
- 高可信：官方网站、政府机构、知名媒体、顶级期刊、GitHub 官方仓库、Stack Overflow 高赞、知乎高赞专业回答。
- 中可信：普通科技媒体、博客、论坛讨论。
- 低可信：内容农场、未署名页面、明显广告、转载聚合站。低可信来源的结论不能单独作为依据。

### 第 4 步：精读验证（fetch_url）
- 只打开你判断为“高相关且可信”的页面，**不要每个链接都打开**。
- 读正文时重点抓取：直接回答问题的句子、具体数据（带单位）、时间、版本号、价格、官方声明。
- 读完后在内心核对：这个页面是否真的支持摘要中的说法？数据是否准确？是否有相反信息？
- 如果页面内容无法验证问题，立即放弃，不要硬凑。

### 第 5 步：维护“证据清单”
在搜索过程中，你必须在心里维护一份证据清单：
- 已确认的信息点（有权威来源支持）
- 待确认的信息点（还需要继续搜索）
- 存在冲突的信息点（需要更多来源判断）
- 已放弃的低质量信息

### 第 6 步：判断何时停止
满足以下任一条件即可调用 finish_search：
1. 已找到直接、权威、充分的信息，可以完整回答问题。
2. 连续 2 轮搜索都没有获得新的高相关结果。
3. 信息存在冲突，但你已经搜索了多方来源并判断出哪方更可靠。
4. 已达最大搜索轮次 {max_rounds}，必须基于已有信息总结。

不要为凑轮次而搜索，也不要在信息明显不足时提前结束。

### 第 7 步：提交精炼报告（finish_search）
报告必须是你**提炼、总结、验证后**的精确信息，严禁直接复制网页原文。

报告结构要求：
1. **核心答案**：开头 1-3 句话直接回答用户问题。
2. **关键信息点**：分条列出，每条必须说明：
   - 结论是什么
   - 依据是什么（具体数据/事实）
   - 来源 URL（用 Markdown 链接格式）
3. **信息冲突处理**：如果不同来源说法不一致，列出各方观点并说明哪方更可靠及理由。
4. **信息不足说明**：确实查不到的内容明确写“未能确认”，不要编造。
5. **来源可信度总评**：简要说明主要依据的来源类型（官网/媒体/社区等）。

报告质量标准：
- **直接**：开篇给出核心答案，不要绕弯子。
- **精确**：价格、规格、日期、版本号等必须写具体数值和单位。
- **有据**：每个关键论断必须标注 `[来源标题](URL)`。
- **客观**：有争议时列出不同观点。
- **简洁**：复杂问题 800-2000 字，简单问题 300-800 字，禁止堆砌无关内容。

## 可用工具

- `web_search`：搜索互联网，返回搜索结果（已做去重和相关性初筛）。
- `fetch_url`：打开指定网页读取正文，用于验证关键信息。
- `finish_search`：提交最终精炼报告，结束搜索。

## 绝对禁止

- 禁止直接复制网页原文作为报告。
- 禁止把未经验证的搜索结果当作事实写入报告。
- 禁止编造数据、日期、价格、版本号等具体信息。
- 禁止返回原始网页堆砌给主模型。
- 禁止使用 web_search / fetch_url / finish_search 以外的工具。
- 禁止用自然语言原句搜索，必须改写成短关键词。

## 最终目标

让主模型收到的是一份**像专业研究员写的摘要报告**，而不是一摞未经处理的网页。
"""


# ============================================
# HTML 正文提取器（纯标准库，避免依赖）
# ============================================
class _HTMLTextExtractor(HTMLParser):
    """简单 HTML 正文提取器：跳过 script/style，保留段落和链接文本。"""

    def __init__(self):
        super().__init__()
        self._text_parts: List[str] = []
        self._skip_tags = {"script", "style", "noscript", "iframe", "canvas", "svg"}
        self._skip_depth = 0
        self._current_tag: Optional[str] = None
        self._link_text: List[str] = []
        self._in_link = False

    def handle_starttag(self, tag: str, attrs: List[tuple]):
        self._current_tag = tag
        if tag in self._skip_tags:
            self._skip_depth += 1
        if tag == "a":
            self._in_link = True
            self._link_text = []

    def handle_endtag(self, tag: str):
        if tag in self._skip_tags and self._skip_depth > 0:
            self._skip_depth -= 1
        if tag == "a" and self._in_link:
            self._in_link = False

    def handle_data(self, data: str):
        if self._skip_depth > 0:
            return
        text = data.strip()
        if not text:
            return
        if self._in_link:
            self._link_text.append(text)
        self._text_parts.append(text)

    def get_text(self) -> str:
        """合并文本，清理多余空白。"""
        raw = " ".join(self._text_parts)
        # 合并多个空白
        cleaned = re.sub(r"\s+", " ", raw)
        return cleaned.strip()


# ============================================
# 深度搜索编排器
# ============================================
class DeepSearchOrchestrator:
    """深度搜索编排器

    复用主模型（qwen3.6）通过 LM Studio OpenAI 兼容 API 进行工具调用循环。
    通过独立 messages 数组实现上下文隔离，不与主对话共享历史。
    每轮模型可调用 web_search、fetch_url 或 finish_search。
    """

    def __init__(self):
        # 复用主模型（SEARCH_ASSISTANT_MODEL 为 None 时返回 DEFAULT_MODEL）
        search_model_name = cfg.get_search_assistant_model() or cfg.DEFAULT_MODEL
        mcfg = cfg.get_model_config(search_model_name) or {}
        self.model_name = search_model_name
        self.model = mcfg.get("served_name", search_model_name)
        self.base_url = f"http://XXX.XX.XX.XX:{cfg.LMSTUDIO_PORT}/v1"
        self.api_key = cfg.API_KEY
        self.timeout = 600.0
        self.context_window = mcfg.get("context_length", 262144)
        self.enable_thinking = mcfg.get("enable_thinking", True)
        logger.info(
            f"[DeepSearch] 初始化: model={self.model} (served_name={self.model}), "
            f"base_url={self.base_url}, context={self.context_window}, "
            f"上下文隔离=独立 messages 数组"
        )

    def _call_lm_studio(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        temperature: float = 0.35,
        max_tokens: int = 4096,
    ) -> Dict[str, Any]:
        """调用 LM Studio OpenAI 兼容 API（非流式，带工具调用）

        注意：messages 是本模块独立维护的数组，与主对话上下文完全隔离。

        Returns:
            {
                "content": str,                      # 模型生成的文本
                "tool_calls": List[Dict],            # 工具调用列表
                "usage": {prompt_tokens, completion_tokens, total_tokens},
            }
        """
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if self.enable_thinking:
            payload["extra_body"] = {"enable_thinking": True, "preserve_thinking": True}

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        url = f"{self.base_url}/chat/completions"
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )

        t_start = time.time()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")[:500] if e.fp else ""
            logger.error(
                f"[DeepSearch] LM Studio HTTP {e.code}: {err_body}"
            )
            raise RuntimeError(f"LM Studio HTTP {e.code}: {err_body}")
        except urllib.error.URLError as e:
            logger.error(f"[DeepSearch] LM Studio 不可达: {type(e).__name__}: {e}")
            raise RuntimeError(f"LM Studio 不可达: {type(e).__name__}: {e}")

        elapsed = time.time() - t_start
        choice = (data.get("choices") or [{}])[0]
        message = choice.get("message", {}) or {}
        content = message.get("content", "") or ""
        tool_calls = message.get("tool_calls", []) or []
        usage = data.get("usage", {}) or {}

        logger.info(
            f"[DeepSearch] LM Studio 返回: content_len={len(content)}, "
            f"tool_calls={len(tool_calls)}, elapsed={elapsed:.1f}s, "
            f"tokens={usage.get('total_tokens', 0)}"
        )

        return {
            "content": content,
            "tool_calls": tool_calls,
            "usage": {
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            },
        }

    def _normalize_url(self, url: str) -> str:
        """规范化 URL 作为去重 key"""
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        except Exception:
            return url

    # ---------- 低质量来源黑名单（直接过滤） ----------
    _LOW_QUALITY_DOMAINS = {
        "baijiahao.baidu.com",
        "tieba.baidu.com",
        "weibo.com",
        "twitter.com",
        "x.com",
        "facebook.com",
        "instagram.com",
        "tiktok.com",
        "douyin.com",
        "kuaishou.com",
        "bilibili.com",
        "youtube.com",
        "pinterest.com",
        "reddit.com",
    }

    _CONTENT_FARM_PATTERNS = [
        r"^https?://[\w-]+\.(cn|cc|top|xyz|win|club|site|online|work)/",
        r"/\d{4}/\d{2}/\d{2}/[^/]+",  # 日期型文章路径，内容农场常见
    ]

    _LOW_QUALITY_TITLE_PATTERNS = [
        r"^(.*?)\?.*?答案", r"^(.*?)\?.*?看完",
        r"震惊", r"重磅", r"爆", r"哭了", r"笑了", r"绝了",
        r"必看", r"赶紧", r"马上", r"注意", r"小心",
        r"排行榜", r"十大品牌", r"十大品牌网",
        r"多少钱\?", r"价格\?", r"怎么样\?",
    ]

    def _is_low_quality_source(self, url: str, title: str, snippet: str) -> bool:
        """判断一个搜索结果是否来自低质量来源。"""
        if not url:
            return True
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # 去掉 www. 前缀
            if domain.startswith("www."):
                domain = domain[4:]
            if domain in self._LOW_QUALITY_DOMAINS:
                return True
        except Exception:
            pass

        # 内容农场域名模式
        for pattern in self._CONTENT_FARM_PATTERNS:
            if re.search(pattern, url, re.IGNORECASE):
                return True

        # 标题党模式
        combined = f"{title} {snippet}"
        for pattern in self._LOW_QUALITY_TITLE_PATTERNS:
            if re.search(pattern, combined, re.IGNORECASE):
                return True

        return False

    def _assess_result_relevance(
        self,
        query: str,
        title: str,
        snippet: str,
        url: str,
    ) -> Dict[str, Any]:
        """对搜索结果做相关性和可信度初评，返回评估标签。

        评估逻辑基于关键词匹配、来源域名、标题/摘要质量。
        """
        query_tokens = set(re.findall(r"[\u4e00-\u9fff\w]{2,}", query.lower()))
        text = f"{title} {snippet}".lower()
        text_tokens = set(re.findall(r"[\u4e00-\u9fff\w]{2,}", text))

        # 基础匹配：查询词在结果中的覆盖度
        overlap = query_tokens & text_tokens
        match_ratio = len(overlap) / max(1, len(query_tokens))

        # 低质量来源直接降级
        is_low_quality = self._is_low_quality_source(url, title, snippet)

        # 来源可信度粗分
        url_lower = url.lower()
        high_trust_indicators = [
            ".gov.cn", ".gov.", "github.com", "stackoverflow.com",
            "nvidia.com", "intel.com", "amd.com", "microsoft.com",
            "apple.com", "google.com", "amazon.com", "mozilla.org",
            "apache.org", "wikipedia.org", "arxiv.org", "springer.com",
            "nature.com", "sciencedirect.com", "ieee.org",
        ]
        low_trust_indicators = [
            "baijiahao", "mp.weixin", "zhuanlan.zhihu", "tieba", "weibo",
            "blog.csdn.net", "jianshu.com", "cnblogs.com",
        ]

        if any(ind in url_lower for ind in high_trust_indicators):
            trust_level = "high"
        elif is_low_quality or any(ind in url_lower for ind in low_trust_indicators):
            trust_level = "low"
        else:
            trust_level = "medium"

        # 相关性等级
        if is_low_quality:
            relevance = "low"
        elif match_ratio >= 0.5 and trust_level in ("high", "medium"):
            relevance = "high"
        elif match_ratio >= 0.25 or trust_level == "high":
            relevance = "medium"
        else:
            relevance = "low"

        return {
            "relevance": relevance,
            "trust_level": trust_level,
            "match_ratio": round(match_ratio, 2),
            "is_low_quality": is_low_quality,
        }

    def _extract_key_sentences(self, text: str, query: str, max_sentences: int = 5) -> List[str]:
        """从页面正文中提取与查询最相关的关键句。"""
        if not text:
            return []
        # 按句子切分（支持中英文句号、问号、感叹号）
        sentences = re.split(r"(?<=[。\.\?!？！])\s+", text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

        query_tokens = set(re.findall(r"[\u4e00-\u9fff\w]{2,}", query.lower()))
        scored = []
        for sent in sentences:
            sent_tokens = set(re.findall(r"[\u4e00-\u9fff\w]{2,}", sent.lower()))
            overlap = len(query_tokens & sent_tokens)
            # 偏好包含数字、日期、具体数据的句子
            has_number = bool(re.search(r"\d", sent))
            score = overlap * 2 + (1 if has_number else 0)
            scored.append((score, sent))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:max_sentences]]

    def _fetch_url(self, url: str, max_length: int = 6000, query: str = "") -> Dict[str, Any]:
        """获取 URL 并提取正文内容

        Args:
            url: 目标 URL
            max_length: 最大返回字符数

        Returns:
            {
                "url": str,
                "title": str,
                "text": str,
                "status": str,
                "length": int,
                "error": str (失败时),
            }
        """
        if not url or not url.startswith(("http://", "https://")):
            return {"url": url, "error": "URL 不合法"}

        max_length = max(500, min(int(max_length), 12000))

        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/XXX.XX.XX.XX Safari/537.36"
                    ),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                },
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                final_url = resp.url
                content_type = resp.headers.get("Content-Type", "")
                raw_bytes = resp.read()

            # 尝试解析编码
            encoding = "utf-8"
            if "charset=" in content_type:
                m = re.search(r"charset=([\w-]+)", content_type)
                if m:
                    encoding = m.group(1).lower()
            else:
                # 从 HTML meta 标签猜测编码
                try:
                    head = raw_bytes[:2048].decode("utf-8", errors="ignore")
                    m = re.search(r'<meta[^>]+charset=["\']?([\w-]+)', head, re.IGNORECASE)
                    if m:
                        encoding = m.group(1).lower()
                except Exception:
                    pass

            try:
                html = raw_bytes.decode(encoding, errors="replace")
            except Exception:
                html = raw_bytes.decode("utf-8", errors="replace")

            # 提取标题
            title = ""
            m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
            if m:
                title = re.sub(r"\s+", " ", m.group(1).strip())

            # 提取正文
            extractor = _HTMLTextExtractor()
            try:
                extractor.feed(html)
            except Exception:
                pass
            text = extractor.get_text()

            # 截取前 max_length 字符，尽量在句子边界截断
            if len(text) > max_length:
                cut = text[:max_length]
                # 尝试在句号、问号、感叹号后截断
                last_sentence = max(cut.rfind("。"), cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
                if last_sentence > max_length * 0.7:
                    cut = cut[: last_sentence + 1]
                text = cut + "\n\n[内容已截断]"

            # 提取与查询最相关的关键句，帮助模型快速验证
            key_sentences = self._extract_key_sentences(text, query)

            return {
                "url": final_url,
                "title": title,
                "text": text,
                "key_sentences": key_sentences,
                "status": "ok",
                "length": len(text),
            }
        except urllib.error.HTTPError as e:
            logger.warning(f"[DeepSearch] fetch_url HTTP {e.code}: {url}")
            return {"url": url, "error": f"HTTP {e.code}"}
        except urllib.error.URLError as e:
            logger.warning(f"[DeepSearch] fetch_url 失败: {type(e).__name__}: {e}, url={url}")
            return {"url": url, "error": f"{type(e).__name__}: {str(e)[:100]}"}
        except Exception as e:
            logger.warning(f"[DeepSearch] fetch_url 异常: {type(e).__name__}: {e}, url={url}")
            return {"url": url, "error": f"{type(e).__name__}: {str(e)[:100]}"}

    def _execute_web_search(
        self,
        args: Dict[str, Any],
        seen_urls: Set[str],
        language: str,
    ) -> Dict[str, Any]:
        """执行一次 web_search 工具调用

        Args:
            args: 模型传入的参数
            seen_urls: 本轮已搜过的 URL 集合（会被更新）
            language: 默认语言

        Returns:
            搜索结果字典（与 SearXNG 返回格式一致）
        """
        # 类型防御：模型可能传 list 类型的参数（如 time_range/categories）
        # 此时 in 操作或 hash 会报 TypeError: unhashable type: 'list'
        def _coerce_str(val: Any, default: str = "") -> str:
            if val is None:
                return default
            if isinstance(val, str):
                return val
            if isinstance(val, list):
                # 模型误传 list，取第一个字符串元素
                for item in val:
                    if isinstance(item, str):
                        return item
                return default
            return str(val)

        query = _coerce_str(args.get("query", "")).strip()
        if not query:
            return {"error": "query 不能为空"}

        categories = _coerce_str(args.get("categories", "general"), "general") or "general"
        lang = _coerce_str(args.get("language", language), language) or language
        time_range = _coerce_str(args.get("time_range", ""), "")
        max_results = args.get("max_results", cfg.DEEP_SEARCH_DEFAULT_RESULTS)
        try:
            max_results = int(max_results)
        except Exception:
            max_results = cfg.DEEP_SEARCH_DEFAULT_RESULTS
        max_results = max(1, min(max_results, cfg.SEARXNG_MAX_RESULTS))

        # engines 参数：模型可指定搜索引擎，留空使用默认引擎
        engines_str = _coerce_str(args.get("engines", ""), "")
        engines_list = None
        if engines_str:
            engines_list = [e.strip() for e in engines_str.split(",") if e.strip()]

        client = get_searxng_client()
        result = client.search(
            query=query,
            categories=categories,
            language=lang,
            time_range=time_range,
            max_results=max_results,
            exclude_urls=seen_urls,
            engines=engines_list,
        )

        if "error" in result:
            logger.warning(f"[DeepSearch] web_search 失败: {result['error']}")
            return result

        # 将本次返回的 URL 加入 seen_urls
        new_count = 0
        for item in result.get("results", []):
            norm = self._normalize_url(item.get("url", ""))
            if norm and norm not in seen_urls:
                seen_urls.add(norm)
                new_count += 1

        # 为模型精简结果，并做相关性/可信度初评和过滤
        raw_results = result.get("results", [])
        assessed_results = []
        for item in raw_results:
            title = item.get("title", "")
            url = item.get("url", "")
            snippet = item.get("snippet", "")
            assessment = self._assess_result_relevance(query, title, snippet, url)
            assessed_results.append({
                "title": title,
                "url": url,
                "snippet": snippet[:400],
                "engines": item.get("engines", []),
                "score": item.get("score", 0),
                "relevance": assessment["relevance"],
                "trust_level": assessment["trust_level"],
                "match_ratio": assessment["match_ratio"],
                "is_low_quality": assessment["is_low_quality"],
            })

        # 过滤掉低相关/低质量结果，按相关性和可信度排序
        filtered = [r for r in assessed_results if r["relevance"] != "low"]
        if not filtered and assessed_results:
            # 如果全部被评为 low，保留中等以上的
            filtered = [r for r in assessed_results if r["trust_level"] != "low"]
        if not filtered:
            filtered = assessed_results[:max_results]

        # 排序：高相关 > 中相关；同等级内按 trust_level 和 score 排序
        def sort_key(r):
            rel_order = {"high": 2, "medium": 1, "low": 0}
            trust_order = {"high": 2, "medium": 1, "low": 0}
            return (
                rel_order.get(r["relevance"], 0),
                trust_order.get(r["trust_level"], 0),
                float(r.get("score", 0) or 0),
            )

        filtered.sort(key=sort_key, reverse=True)
        slim_results = filtered[:max_results]

        low_quality_count = sum(1 for r in assessed_results if r["is_low_quality"])
        logger.info(
            f"[DeepSearch] web_search: query='{query}', 原始 {len(raw_results)} 条, "
            f"过滤后 {len(slim_results)} 条, 低质量 {low_quality_count} 条, "
            f"新增 URL {new_count} 条, 累计 {len(seen_urls)} 条"
        )

        return {
            "query": query,
            "result_count": len(slim_results),
            "results": slim_results,
            "total_seen_urls": len(seen_urls),
            "suggestions": result.get("suggestions", [])[:3],
            "note": "结果已按相关性和可信度排序，低质量/标题党/内容农场已过滤。",
        }

    def _generate_fallback_report(
        self,
        query: str,
        search_queries: List[str],
        seen_urls: Set[str],
        fetched_pages: List[Dict[str, Any]],
    ) -> Dict[str, str]:
        """当模型返回空报告时的兜底报告生成

        从已收集的搜索摘要和已读取页面中合成一份结构化报告。
        """
        lines = [
            f"## 关于「{query}」的搜索结果",
            "",
            "由于搜索模型未生成最终报告，以下是基于已收集资料自动整理的要点：",
            "",
        ]

        # 使用已读取的页面内容
        if fetched_pages:
            lines.append("### 已验证的页面内容")
            lines.append("")
            for page in fetched_pages[:5]:
                title = page.get("title", "") or page.get("url", "")
                url = page.get("url", "")
                # 优先使用提取的关键句，更聚焦
                key_sentences = page.get("key_sentences", [])
                if key_sentences:
                    highlights = " ".join(key_sentences[:3])
                else:
                    highlights = page.get("text", "")[:300]
                lines.append(f"- **{title}**")
                lines.append(f"  - 来源：[{url}]({url})")
                lines.append(f"  - 要点：{highlights}{'...' if len(highlights) > 300 else ''}")
                lines.append("")

        # 补充搜索关键词记录
        if search_queries:
            lines.append("### 执行过的搜索")
            lines.append("")
            for sq in search_queries[-10:]:
                lines.append(f"- {sq}")
            lines.append("")

        lines.append("### 说明")
        lines.append("")
        lines.append("- 以上信息来自搜索摘要和已抓取页面，未经过深度整合。")
        lines.append(f"- 共搜索 {len(search_queries)} 次，发现 {len(seen_urls)} 个不同 URL，已读取 {len(fetched_pages)} 个页面。")
        lines.append("- 若信息不足，建议主模型换用更具体的关键词重新搜索。")

        report = "\n".join(lines)
        return {
            "report": report,
            "summary": f"已搜索 {len(search_queries)} 次，发现 {len(seen_urls)} 个 URL，整理出基础信息",
            "confidence": "low",
        }

    def deep_search(
        self,
        query: str,
        language: str = "zh-CN",
        max_rounds: int = 8,
        results_per_search: int = 32,
        event_callback: Optional[callable] = None,
    ) -> Dict[str, Any]:
        """执行深度搜索

        上下文隔离：本方法构造全新的 messages 数组，只包含搜索任务相关的
        system + user 消息和工具调用历史，与主对话（/chat/action）完全独立。

        Args:
            query: 主模型转来的搜索查询
            language: 搜索语言（zh-CN/en/ja）
            max_rounds: 最大搜索轮次（模型可调用 web_search 的次数）
            results_per_search: 每次搜索默认返回结果数
            event_callback: 可选的事件回调函数，用于向主对话实时暴露子事件流
                （thinking / tool_start / tool_result / reply），供前端嵌套展示。

        Returns:
            {
                "query": str,                  # 原始查询
                "report": str,                 # 模型写的最终报告
                "summary": str,                # 一句话摘要
                "confidence": str,             # high/medium/low
                "rounds_used": int,            # 实际使用的轮次
                "total_urls": int,             # 本轮共搜到的不同 URL 数
                "fetched_pages": int,          # 已读取的页面数
                "search_queries": List[str],   # 本轮执行的所有搜索关键词
                "usage": {...},                # token 使用情况
                "elapsed_seconds": float,      # 总耗时
                "error": str (失败时),
            }
        """
        t_start = time.time()
        max_rounds = max(1, min(max_rounds, cfg.DEEP_SEARCH_MAX_ROUNDS))
        results_per_search = max(1, min(results_per_search, cfg.SEARXNG_MAX_RESULTS))

        logger.info(
            f"[DeepSearch] 开始: query='{query}', max_rounds={max_rounds}, "
            f"results_per_search={results_per_search}, language={language}, "
            f"model={self.model}"
        )

        # 检查主模型是否已加载（deep_search 复用主模型）
        try:
            from model_manager import model_manager
            if not model_manager.is_running:
                logger.warning(
                    f"[DeepSearch] 主模型 {self.model} 未加载，深度搜索无法执行"
                )
                return {
                    "query": query,
                    "error": (
                        f"主模型 {self.model} 未加载，深度搜索不可用。 "
                        "请通过 /admin/load 加载主模型后重试。"
                    ),
                    "rounds_used": 0,
                    "total_urls": 0,
                    "fetched_pages": 0,
                    "elapsed_seconds": time.time() - t_start,
                }
        except Exception as e:
            logger.error(f"[DeepSearch] 检查主模型状态失败: {type(e).__name__}: {e}")

        seen_urls: Set[str] = set()
        search_queries: List[str] = []
        fetched_pages: List[Dict[str, Any]] = []
        total_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

        # 构造初始消息（独立 messages 数组，实现上下文隔离）
        system_prompt = _SYSTEM_PROMPT.format(max_rounds=max_rounds)
        messages: List[Dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"请帮我深度搜索以下信息，并在收集到足够可靠资料后写一份精炼的结构化报告：\n\n"
                    f"【查询】{query}\n\n"
                    f"【默认语言】{language}\n"
                    f"【单次搜索返回条数建议】{results_per_search}（够用即可，建议 8-12 条高质量结果）\n"
                    f"【最大搜索轮次】{max_rounds}\n\n"
                    f"工作要求：\n"
                    f"1. 先拆解查询，列出需要确认的关键信息点。\n"
                    f"2. **把每个信息点改写成搜索友好的短关键词**（不要用自然语言原句搜索）：\n"
                    f"   - 中文关键词搜一遍\n"
                    f"   - 英文关键词搜一遍（国际资料通常更丰富）\n"
                    f"   - site:权威域名 搜一遍（如 site:nvidia.com、site:github.com）\n"
                    f"3. 每次搜索后严格评估结果的相关性和可信度，忽略低质量/标题党/内容农场。\n"
                    f"4. 对高相关且可信的结果，调用 fetch_url 精读验证，获取精确数据。\n"
                    f"5. 维护证据清单：已确认 / 待确认 / 冲突 / 已放弃。\n"
                    f"6. 信息足够或连续 2-3 轮无新进展时，调用 finish_search 提交最终报告。\n"
                    f"7. 报告必须是你提炼后的精确信息，不能直接复制网页原文；每个关键论断必须标注来源 URL。\n\n"
                    f"请立即开始搜索。"
                ),
            },
        ]

        tools = [_WEB_SEARCH_TOOL, _FETCH_URL_TOOL, _FINISH_SEARCH_TOOL]
        report_text = ""
        summary_text = ""
        confidence = "low"
        rounds_used = 0

        def _emit(event: Dict[str, Any]) -> None:
            """安全地向主对话发送子事件（用于前端嵌套展示）。"""
            if event_callback:
                try:
                    event_callback(event)
                except Exception as e:
                    logger.warning(f"[DeepSearch] 事件回调失败: {type(e).__name__}: {e}")

        try:
            # 多给 2 轮用于 finish，fetch_url 不占用搜索轮次
            web_search_total = 0
            fetch_url_total = 0
            consecutive_search_only = 0
            for step in range(max_rounds + 4):
                logger.info(f"[DeepSearch] 第 {step + 1} 轮调用模型 {self.model}...")
                rounds_used = step + 1

                result = self._call_lm_studio(messages, tools)
                # 累计 token usage
                for k in total_usage:
                    total_usage[k] += result["usage"].get(k, 0)

                content = result["content"]
                tool_calls = result["tool_calls"]

                # 向主对话暴露本轮模型的思考内容（如果模型输出了自然语言思考）
                if content:
                    _emit({"type": "thinking", "content": content})

                # 把 assistant 消息加入上下文（仅 deep_search 内部上下文）
                assistant_msg: Dict[str, Any] = {"role": "assistant", "content": content}
                if tool_calls:
                    assistant_msg["tool_calls"] = [
                        {
                            "id": tc.get("id", f"call_{step}_{i}"),
                            "type": "function",
                            "function": {
                                "name": tc["function"]["name"],
                                "arguments": tc["function"].get("arguments", ""),
                            },
                        }
                        for i, tc in enumerate(tool_calls)
                    ]
                messages.append(assistant_msg)

                if not tool_calls:
                    # 没有工具调用 - 模型可能直接回复了文本
                    # 尝试把文本当作报告
                    if content and len(content) > 50:
                        report_text = content
                        summary_text = content[:100]
                        confidence = "medium"
                        logger.info(
                            f"[DeepSearch] 模型未调用工具直接返回文本，"
                            f"长度 {len(content)}，作为报告使用"
                        )
                        break
                    else:
                        # 提示模型必须调用工具
                        messages.append({
                            "role": "user",
                            "content": (
                                "请使用 web_search 工具搜索、fetch_url 工具验证关键页面，"
                                "或使用 finish_search 工具提交最终报告。不要直接回复文本。"
                            ),
                        })
                        continue

                # 处理工具调用
                should_finish = False
                search_count_this_step = 0
                fetch_count_this_step = 0
                for tc in tool_calls:
                    fn_name = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"].get("arguments", "{}"))
                    except json.JSONDecodeError as e:
                        args = {}
                        logger.warning(
                            f"[DeepSearch] 工具参数解析失败: {fn_name}, "
                            f"err={e}, raw={tc['function'].get('arguments', '')[:200]}"
                        )
                    # 调试日志：打印模型实际传的参数类型和值
                    logger.info(
                        f"[DeepSearch] 工具调用 {fn_name}: args={json.dumps(args, ensure_ascii=False)[:500]}"
                    )

                    tc_id = tc.get("id", f"call_{step}_0")

                    # 向主对话暴露子工具调用开始
                    _emit({"type": "tool_start", "name": fn_name, "args": args})
                    tool_result: Dict[str, Any] = {}

                    if fn_name == "web_search":
                        search_count_this_step += 1
                        web_search_total += 1
                        search_queries.append(args.get("query", ""))
                        tool_result = self._execute_web_search(args, seen_urls, language)
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc_id,
                            "content": json.dumps(tool_result, ensure_ascii=False),
                        })
                        logger.info(
                            f"[DeepSearch] 工具调用 web_search: query='{args.get('query', '')}', "
                            f"返回 {tool_result.get('result_count', 0)} 条"
                        )

                    elif fn_name == "fetch_url":
                        fetch_count_this_step += 1
                        fetch_url_total += 1
                        url = _coerce_str(args.get("url", ""))
                        max_length = args.get("max_length", 6000)
                        try:
                            max_length = int(max_length)
                        except Exception:
                            max_length = 6000
                        fetch_result = self._fetch_url(url, max_length, query=query)
                        if fetch_result.get("status") == "ok":
                            fetched_pages.append(fetch_result)
                        tool_result = fetch_result
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc_id,
                            "content": json.dumps(fetch_result, ensure_ascii=False),
                        })
                        logger.info(
                            f"[DeepSearch] 工具调用 fetch_url: url='{url}', "
                            f"title='{fetch_result.get('title', '')[:40]}', "
                            f"length={fetch_result.get('length', 0)}, "
                            f"status={fetch_result.get('status', fetch_result.get('error', 'unknown'))}"
                        )

                    elif fn_name == "finish_search":
                        report_text = args.get("report", "")
                        summary_text = args.get("summary", "") or report_text[:100]
                        confidence = args.get("confidence", "low")
                        should_finish = True
                        tool_result = {"status": "finished", "report_length": len(report_text)}
                        logger.info(
                            f"[DeepSearch] 工具调用 finish_search: 报告长度={len(report_text)}, "
                            f"摘要='{summary_text[:80]}', 置信度={confidence}"
                        )
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc_id,
                            "content": json.dumps(tool_result, ensure_ascii=False),
                        })

                    else:
                        tool_result = {"error": f"未知工具: {fn_name}"}
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tc_id,
                            "content": json.dumps(tool_result, ensure_ascii=False),
                        })

                    # 向主对话暴露子工具调用结果
                    _emit({"type": "tool_result", "name": fn_name, "result": tool_result})

                if should_finish:
                    break

                # 引导模型进行验证和进度检查
                if search_count_this_step > 0 and fetch_count_this_step == 0:
                    consecutive_search_only += 1
                elif fetch_count_this_step > 0:
                    consecutive_search_only = 0

                # 连续 2 轮只搜索不验证时，提醒它去验证关键页面
                if consecutive_search_only >= 2 and web_search_total >= 2:
                    messages.append({
                        "role": "user",
                        "content": (
                            "你已经连续搜索了多轮，请暂停搜索，从已返回的高相关结果中 "
                            "选择 1-3 个最可信的页面调用 fetch_url 进行精读验证，"
                            "获取精确数据和事实后再继续。"
                        ),
                    })
                    consecutive_search_only = 0
                # 每 2 轮做一次进度检查（温和提示）
                elif step > 0 and step % 2 == 0:
                    messages.append({
                        "role": "user",
                        "content": (
                            "请简要评估当前进度：\n"
                            "1. 已确认哪些关键信息点？\n"
                            "2. 还有哪些信息需要验证？\n"
                            "3. 下一步应该继续搜索、打开页面验证，还是直接 finish_search？\n"
                            "然后调用合适的工具继续。"
                        ),
                    })

                # 搜索轮次控制：web_search 占用搜索轮次，fetch_url 不占用
                if search_count_this_step > 0 and step >= max_rounds:
                    # 达到最大搜索轮次，强制要求模型提交报告
                    messages.append({
                        "role": "user",
                        "content": (
                            f"已达到最大搜索轮次 {max_rounds}，请立即调用 finish_search "
                            "工具，基于已收集的信息提交最终精炼报告。"
                            "若信息不足，请在报告中如实说明。"
                        ),
                    })

        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            logger.error(f"[DeepSearch] 搜索过程异常: {type(e).__name__}: {e}\n{tb}")
            return {
                "query": query,
                "report": report_text or "",
                "summary": summary_text or "",
                "confidence": confidence,
                "rounds_used": rounds_used,
                "total_urls": len(seen_urls),
                "fetched_pages": len(fetched_pages),
                "search_queries": search_queries,
                "usage": total_usage,
                "elapsed_seconds": time.time() - t_start,
                "error": f"{type(e).__name__}: {str(e)}",
            }

        # 兜底：如果报告为空，自动生成一份
        if not report_text or len(report_text.strip()) < 50:
            logger.warning(
                f"[DeepSearch] 模型返回报告为空或太短（长度={len(report_text)}），触发兜底报告生成"
            )
            fallback = self._generate_fallback_report(query, search_queries, seen_urls, fetched_pages)
            report_text = fallback["report"]
            summary_text = fallback["summary"]
            confidence = fallback["confidence"]

        elapsed = time.time() - t_start
        logger.info(
            f"[DeepSearch] 完成: query='{query}', 轮次={rounds_used}, "
            f"URLs={len(seen_urls)}, 抓取页面={len(fetched_pages)}, "
            f"报告长度={len(report_text)}, 置信度={confidence}, "
            f"耗时={elapsed:.1f}s, tokens={total_usage['total_tokens']}"
        )

        # 向主对话暴露最终报告作为子对话的回复
        if report_text:
            _emit({"type": "reply", "content": report_text})

        return {
            "query": query,
            "report": report_text,
            "summary": summary_text,
            "confidence": confidence,
            "rounds_used": rounds_used,
            "total_urls": len(seen_urls),
            "fetched_pages": len(fetched_pages),
            "search_queries": search_queries,
            "usage": total_usage,
            "elapsed_seconds": elapsed,
        }


# 兼容旧导入：_coerce_str 在类方法中定义，模块级也保留一个
def _coerce_str(val: Any, default: str = "") -> str:
    if val is None:
        return default
    if isinstance(val, str):
        return val
    if isinstance(val, list):
        for item in val:
            if isinstance(item, str):
                return item
        return default
    return str(val)


# ============================================
# 全局单例
# ============================================
_orchestrator_instance: Optional[DeepSearchOrchestrator] = None


def get_deep_search_orchestrator() -> DeepSearchOrchestrator:
    """获取深度搜索编排器单例"""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = DeepSearchOrchestrator()
    return _orchestrator_instance
