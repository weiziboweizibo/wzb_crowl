"""SENTINEL-OSINT Sub-Agent 实现

5 个 Sub-Agent，每个负责一条调查线：
    UsernameAgent   — 账号线（Maigret + Sherlock + SearXNG）
    EmailAgent      — 邮箱线（Holehe + SearXNG 泄露搜索）
    DomainAgent     — 域名线（theHarvester + SearXNG + Wayback）
    FaceAgent       — 人脸线（SearXNG 图片搜索，CompreFace 不可用时降级）
    ClearWebAgent   — 清网线（SearXNG + Wayback）

LLM 调用通过统一后端代理（http://localhost:9000/v1/chat/completions）。
"""
import asyncio
import json
import time
from typing import Any, Dict, List, Optional

import httpx

from .config import (
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MAX_TOKENS,
    LLM_MODEL,
    LLM_TEMPERATURE,
    LLM_TIMEOUT,
    SUB_AGENT_TIMEOUT,
)
from .models import SubAgentResult
from .tool_wrappers import (
    HarvesterTool,
    HoleheTool,
    MaigretTool,
    SherlockTool,
    SearXNGSearchTool,
    WaybackTool,
)


# ============================================
# LLM 调用
# ============================================
async def call_llm(
    messages: List[Dict[str, str]],
    temperature: float = 0.3,
    max_tokens: int = 1000,
) -> str:
    """通过统一后端代理调用 LM Studio

    失败时返回空字符串，不抛异常。
    """
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(LLM_TIMEOUT)) as client:
            resp = await client.post(
                f"{LLM_BASE_URL}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {LLM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": LLM_MODEL,
                    "messages": messages,
                    "stream": False,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            if resp.status_code != 200:
                return ""
            data = resp.json()
            return data["choices"][0]["message"]["content"]
    except Exception:
        return ""


def _extract_json(text: str) -> Optional[Dict[str, Any]]:
    """从 LLM 文本中提取 JSON 对象"""
    if not text:
        return None
    # 直接尝试解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 尝试提取代码块中的 JSON
    if "```" in text:
        parts = text.split("```")
        for i in range(1, len(parts), 2):
            block = parts[i]
            # 去掉可能的语言标识（json）
            if block.startswith("json"):
                block = block[4:]
            block = block.strip()
            try:
                return json.loads(block)
            except json.JSONDecodeError:
                continue
    # 尝试找到第一个 { 和最后一个 }
    first = text.find("{")
    last = text.rfind("}")
    if 0 <= first < last:
        try:
            return json.loads(text[first:last + 1])
        except json.JSONDecodeError:
            pass
    return None


# ============================================
# Sub-Agent 基类
# ============================================
class BaseAgent:
    """Sub-Agent 基类"""
    name: str = "base"
    description: str = "Sub-Agent 基类"

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        raise NotImplementedError

    async def _summarize(
        self,
        query: str,
        raw_findings: List[Any],
        errors: List[str],
    ) -> str:
        """用 LLM 将原始结果压缩为结构化 JSON 摘要"""
        if not raw_findings and errors:
            return json.dumps({"summary": "无可用结果", "errors": errors}, ensure_ascii=False)

        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个 OSINT 情报分析助手。请将原始调查结果压缩为结构化 JSON 摘要。"
                    "输出 JSON 格式：{\"summary\": \"简短描述\", \"key_findings\": [\"关键发现1\", \"关键发现2\"], \"confidence\": 0.0-1.0, \"sources\": [\"来源1\"]}。"
                    "只输出 JSON，不要其他内容。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"查询目标: {query}\n\n"
                    f"原始结果:\n{json.dumps(raw_findings[:50], ensure_ascii=False, indent=2)[:4000]}\n\n"
                    f"错误信息:\n{json.dumps(errors, ensure_ascii=False)}"
                ),
            },
        ]
        text = await call_llm(messages, temperature=LLM_TEMPERATURE, max_tokens=1000)
        if not text:
            # LLM 不可用时，使用简化摘要
            return json.dumps({
                "summary": f"收集到 {len(raw_findings)} 条原始结果",
                "key_findings": [],
                "confidence": 0.3,
                "sources": [],
                "errors": errors,
            }, ensure_ascii=False)
        return text


# ============================================
# UsernameAgent — 账号线
# ============================================
class UsernameAgent(BaseAgent):
    name = "username"
    description = "用户名调查：Maigret + Sherlock + SearXNG"

    def __init__(self):
        self.maigret = MaigretTool()
        self.sherlock = SherlockTool()
        self.searxng = SearXNGSearchTool()

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        start = time.time()
        target = query.strip()
        errors: List[str] = []
        raw_findings: List[Any] = []

        # 并发调用三个工具
        tasks = [
            self.maigret.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.sherlock.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.searxng.run(target, timeout=SUB_AGENT_TIMEOUT),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for idx, res in enumerate(results):
            tool_names = ["maigret", "sherlock", "searxng"]
            if isinstance(res, Exception):
                errors.append(f"{tool_names[idx]} 异常: {res}")
            elif isinstance(res, dict):
                if res.get("error"):
                    errors.append(f"{tool_names[idx]}: {res['error']}")
                raw_findings.extend(res.get("findings", []))

        # LLM 归纳
        summary = await self._summarize(target, raw_findings, errors)

        status = "success" if raw_findings else ("partial" if errors else "fail")
        return SubAgentResult(
            agent_name=self.name,
            status=status,
            summary=summary,
            raw_findings=raw_findings,
            errors=errors,
            duration_ms=int((time.time() - start) * 1000),
        )


# ============================================
# EmailAgent — 邮箱线（含泄露库查询）
# ============================================
class EmailAgent(BaseAgent):
    name = "email"
    description = "邮箱调查：Holehe + SearXNG 泄露搜索 + dump-hub/Leaky 泄露库"

    def __init__(self):
        self.holehe = HoleheTool()
        self.searxng = SearXNGSearchTool()
        self._leak_client = None  # 延迟初始化

    def _get_leak_client(self):
        """延迟获取泄露库客户端"""
        if self._leak_client is None:
            try:
                from .services.leak_lookup import LeakLookupClient
                from .config import DUMP_HUB_URL, LEAKY_URL
                self._leak_client = LeakLookupClient(DUMP_HUB_URL, LEAKY_URL)
            except Exception:
                self._leak_client = False
        return self._leak_client if self._leak_client is not False else None

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        start = time.time()
        target = query.strip()
        errors: List[str] = []
        raw_findings: List[Any] = []

        # SearXNG 搜索邮箱泄露
        leak_query = f'"{target}" leak OR breach OR dump'
        tasks = [
            self.holehe.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.searxng.run(leak_query, timeout=SUB_AGENT_TIMEOUT),
        ]

        # 泄露库查询（dump-hub + Leaky）
        leak_client = self._get_leak_client()
        if leak_client is not None:
            tasks.append(leak_client.search_email(target))
            tool_names = ["holehe", "searxng", "leak_lookup"]
        else:
            tool_names = ["holehe", "searxng"]

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for idx, res in enumerate(results):
            tool_name = tool_names[idx] if idx < len(tool_names) else f"tool_{idx}"
            if isinstance(res, Exception):
                errors.append(f"{tool_name} 异常: {res}")
            elif isinstance(res, dict):
                if res.get("error"):
                    errors.append(f"{tool_name}: {res['error']}")
                # 泄露库返回 breaches 字段
                if "breaches" in res:
                    raw_findings.extend(res.get("breaches", []))
                    raw_findings.append({
                        "source": "leak_db",
                        "plaintext_count": res.get("plaintext_count", 0),
                        "total_count": res.get("total_count", 0),
                    })
                else:
                    raw_findings.extend(res.get("findings", []))

        summary = await self._summarize(target, raw_findings, errors)
        status = "success" if raw_findings else ("partial" if errors else "fail")
        return SubAgentResult(
            agent_name=self.name,
            status=status,
            summary=summary,
            raw_findings=raw_findings,
            errors=errors,
            duration_ms=int((time.time() - start) * 1000),
        )


# ============================================
# DomainAgent — 域名线
# ============================================
class DomainAgent(BaseAgent):
    name = "domain"
    description = "域名调查：theHarvester + SearXNG + Wayback"

    def __init__(self):
        self.harvester = HarvesterTool()
        self.searxng = SearXNGSearchTool()
        self.wayback = WaybackTool()

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        start = time.time()
        target = query.strip()
        errors: List[str] = []
        raw_findings: List[Any] = []

        tasks = [
            self.harvester.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.searxng.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.wayback.run(target, timeout=SUB_AGENT_TIMEOUT),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        tool_names = ["theharvester", "searxng", "wayback"]
        for idx, res in enumerate(results):
            if isinstance(res, Exception):
                errors.append(f"{tool_names[idx]} 异常: {res}")
            elif isinstance(res, dict):
                if res.get("error"):
                    errors.append(f"{tool_names[idx]}: {res['error']}")
                raw_findings.extend(res.get("findings", []))

        summary = await self._summarize(target, raw_findings, errors)
        status = "success" if raw_findings else ("partial" if errors else "fail")
        return SubAgentResult(
            agent_name=self.name,
            status=status,
            summary=summary,
            raw_findings=raw_findings,
            errors=errors,
            duration_ms=int((time.time() - start) * 1000),
        )


# ============================================
# FaceAgent — 人脸线（CompreFace + SearXNG 图片搜索 + VRAG 多跳）
# ============================================
class FaceAgent(BaseAgent):
    name = "face"
    description = "人脸调查：CompreFace 人脸识别 + SearXNG 图片搜索 + VRAG 多跳"

    def __init__(self):
        self.searxng = SearXNGSearchTool()
        self._compreface = None  # 延迟初始化
        self._vrag = None

    def _get_compreface(self):
        """延迟获取 CompreFace 客户端"""
        if self._compreface is None:
            try:
                from .services.compreface_client import CompreFaceClient
                from .config import COMPREFACE_URL, COMPREFACE_API_KEY
                import os
                self._compreface = CompreFaceClient(
                    base_url=COMPREFACE_URL,
                    api_key=os.environ.get("COMPREFACE_API_KEY", COMPREFACE_API_KEY),
                )
            except Exception:
                self._compreface = False
        return self._compreface if self._compreface is not False else None

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        start = time.time()
        target = query.strip()
        errors: List[str] = []
        raw_findings: List[Any] = []

        # 1. SearXNG 图片搜索
        res = await self.searxng.run(
            target,
            timeout=SUB_AGENT_TIMEOUT,
            categories="images",
        )
        if isinstance(res, dict):
            if res.get("error"):
                errors.append(res["error"])
            raw_findings.extend(res.get("findings", []))

        # 2. CompreFace 人脸搜索（如果 query 是图片路径/URL）
        compreface = self._get_compreface()
        if compreface is not None and (target.startswith("http") or target.startswith("/")):
            try:
                matches = await compreface.search_face(target)
                raw_findings.extend(matches)
            except Exception as e:
                errors.append(f"CompreFace: {e}")

        # 3. VRAG 多跳搜索（可选，图片 URL 时触发）
        if target.startswith("http") and target.endswith((".jpg", ".png", ".jpeg")):
            try:
                from .agents.vrag_agent import VRAGAgent
                vrag = VRAGAgent()
                hop_findings = await vrag.dynamic_dag_search(target, context=query)
                for hop in hop_findings:
                    raw_findings.extend(hop.get("findings", []))
            except Exception as e:
                errors.append(f"VRAG: {e}")

        summary = await self._summarize(target, raw_findings, errors)
        status = "success" if raw_findings else ("partial" if errors else "fail")
        return SubAgentResult(
            agent_name=self.name,
            status=status,
            summary=summary,
            raw_findings=raw_findings,
            errors=errors,
            duration_ms=int((time.time() - start) * 1000),
        )


# ============================================
# ClearWebAgent — 清网线
# ============================================
class ClearWebAgent(BaseAgent):
    name = "clearweb"
    description = "清网调查：SearXNG + Wayback"

    def __init__(self):
        self.searxng = SearXNGSearchTool()
        self.wayback = WaybackTool()

    async def run(self, query: str, case_id: str = "") -> SubAgentResult:
        start = time.time()
        target = query.strip()
        errors: List[str] = []
        raw_findings: List[Any] = []

        tasks = [
            self.searxng.run(target, timeout=SUB_AGENT_TIMEOUT),
            self.wayback.run(target, timeout=SUB_AGENT_TIMEOUT),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        tool_names = ["searxng", "wayback"]
        for idx, res in enumerate(results):
            if isinstance(res, Exception):
                errors.append(f"{tool_names[idx]} 异常: {res}")
            elif isinstance(res, dict):
                if res.get("error"):
                    errors.append(f"{tool_names[idx]}: {res['error']}")
                raw_findings.extend(res.get("findings", []))

        summary = await self._summarize(target, raw_findings, errors)
        status = "success" if raw_findings else ("partial" if errors else "fail")
        return SubAgentResult(
            agent_name=self.name,
            status=status,
            summary=summary,
            raw_findings=raw_findings,
            errors=errors,
            duration_ms=int((time.time() - start) * 1000),
        )


# ============================================
# Agent 注册表
# ============================================
def _build_agent_registry() -> Dict[str, BaseAgent]:
    """构建 Agent 注册表"""
    return {
        "username": UsernameAgent(),
        "email": EmailAgent(),
        "domain": DomainAgent(),
        "face": FaceAgent(),
        "clearweb": ClearWebAgent(),
    }


AGENT_REGISTRY: Dict[str, BaseAgent] = _build_agent_registry()


def get_agent(name: str) -> Optional[BaseAgent]:
    """获取 Agent 实例"""
    return AGENT_REGISTRY.get(name)


def list_agents() -> List[Dict[str, str]]:
    """列出所有 Agent"""
    return [
        {"name": agent.name, "description": agent.description}
        for agent in AGENT_REGISTRY.values()
    ]
