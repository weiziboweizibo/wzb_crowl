"""SENTINEL-OSINT 编排器

Supervisor 类编排完整调查流程：
    1. Scope   — LLM 分析输入，输出 Brief（调查规划）
    2. Research — 根据 Brief 并发调用 sub-agents
    3. Reflect  — LLM 审查覆盖度，不足时补刀
    4. Resolve  — PersonResolver 跨源实体消歧 + Neo4j 图谱
    5. Write    — Writer 服务（Qwen3-32B GPU）生成结构化 Markdown 报告

每个阶段记录耗时。异常处理：任一 sub-agent 失败不影响其他。
所有外部服务（Neo4j/Milvus/CompreFace/多 LLM）不可用时优雅降级。
"""
import asyncio
import json
import time
import uuid
from typing import Any, Dict, List, Tuple

from .config import (
    DEFAULT_DIMENSIONS,
    DIMENSION_AGENT_MAP,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
    MAX_REFLECTION_ROUNDS,
    SUB_AGENT_TIMEOUT,
)
from .models import (
    Brief,
    InvestigationReport,
    InvestigationRequest,
    SubAgentResult,
)
from .storage import save_audit, save_investigation
from .sub_agents import AGENT_REGISTRY, call_llm


class Supervisor:
    """SENTINEL 调查编排器"""

    def __init__(self):
        # 维度 → Agent 名称映射
        self.dimension_map = dict(DIMENSION_AGENT_MAP)
        # 延迟初始化的高级服务（避免启动时连接失败）
        self._person_resolver = None
        self._writer = None
        self._llm_client = None

    def _get_person_resolver(self):
        """延迟获取 PersonResolver（失败降级）"""
        if self._person_resolver is None:
            try:
                from .services.person_resolver import PersonResolver
                from .config import NEO4J_URL, NEO4J_USER, NEO4J_PASS, MILVUS_HOST, MILVUS_PORT, COMPREFACE_URL, COMPREFACE_API_KEY
                import os
                self._person_resolver = PersonResolver(
                    neo4j_url=NEO4J_URL,
                    neo4j_user=NEO4J_USER,
                    neo4j_pass=NEO4J_PASS,
                    milvus_host=MILVUS_HOST,
                    milvus_port=MILVUS_PORT,
                    compreface_url=COMPREFACE_URL,
                    compreface_api_key=os.environ.get("COMPREFACE_API_KEY", COMPREFACE_API_KEY),
                )
            except Exception as e:
                print(f"[sentinel] PersonResolver 初始化失败（降级）: {e}")
                self._person_resolver = False  # 标记不可用
        return self._person_resolver if self._person_resolver is not False else None

    def _get_writer(self):
        """延迟获取 Writer 服务"""
        if self._writer is None:
            try:
                from .agents.writer import WriterService
                self._writer = WriterService()
            except Exception as e:
                print(f"[sentinel] Writer 初始化失败（降级）: {e}")
                self._writer = False
        return self._writer if self._writer is not False else None

    def _get_llm_client(self):
        """延迟获取多 LLM 客户端"""
        if self._llm_client is None:
            try:
                from .services.llm_clients import LLMClient
                self._llm_client = LLMClient()
            except Exception as e:
                print(f"[sentinel] LLMClient 初始化失败（降级）: {e}")
                self._llm_client = False
        return self._llm_client if self._llm_client is not False else None

    async def investigate(self, request: InvestigationRequest) -> InvestigationReport:
        """执行完整调查流程"""
        inv_id = f"inv_{uuid.uuid4().hex[:12]}"
        case_id = request.case_id or f"case_{uuid.uuid4().hex[:8]}"
        created_at = time.time()

        report = InvestigationReport(
            id=inv_id,
            case_id=case_id,
            query=request.query,
            status="running",
            created_at=created_at,
        )

        try:
            # 阶段 1：Scope
            brief, scope_ms = await self._scope(request)
            report.brief = brief.model_dump()

            # 阶段 2 + 3：Research + Reflect
            sub_results, reflection, research_ms = await self._research_with_reflect(
                request.query, brief, case_id
            )
            report.sub_results = {
                k: v.model_dump() if isinstance(v, SubAgentResult) else v
                for k, v in sub_results.items()
            }
            report.reflection = reflection

            # 阶段 4：Resolve — PersonResolver 跨源实体消歧 + Neo4j 图谱
            person_clusters = await self._resolve(sub_results)

            # 阶段 5：Write — Writer 服务（Qwen3-32B GPU）生成报告
            final_report, write_ms = await self._write(brief, sub_results, person_clusters)
            report.final_report = final_report

            report.status = "completed"
            report.finished_at = time.time()
            report.duration_ms = int((report.finished_at - created_at) * 1000)

        except Exception as e:
            report.status = "failed"
            report.reflection = f"调查失败: {e}"
            report.finished_at = time.time()
            report.duration_ms = int((report.finished_at - created_at) * 1000)

        # 保存到 SQLite + 审计日志
        try:
            save_investigation(report.model_dump())
            save_audit({
                "case_id": case_id,
                "actor": "sentinel",
                "target_type": request.target_type.value
                    if hasattr(request.target_type, "value")
                    else str(request.target_type),
                "target_val": request.query,
                "tools_used": list({
                    tool
                    for res in report.sub_results.values()
                    if isinstance(res, dict)
                    for tool in res.get("tools_used", [])
                }),
                "sources_hit": list({
                    src
                    for res in report.sub_results.values()
                    if isinstance(res, dict)
                    for src in res.get("sources_hit", [])
                }),
                "confidence": brief.confidence_threshold,
                "created_at": time.time(),
            })
        except Exception:
            # 存储失败不影响返回
            pass

        return report

    # ============================================
    # 阶段 1：Scope
    # ============================================
    async def _scope(self, request: InvestigationRequest) -> Tuple[Brief, int]:
        """分析输入，生成 Brief"""
        start = time.time()
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个 OSINT 调查规划器。请分析用户输入并输出 JSON 格式的调查规划 brief。"
                    "字段：target_type（person/organization/event/asset）, name, aliases（数组）, "
                    "known_clues（对象）, confidence_threshold（0-1）, coverage_dimensions（数组，"
                    "可选值：账号/邮箱/泄露/域名/人脸/ClearWeb）。"
                    "只输出 JSON，不要其他内容。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"用户输入: {request.query}\n"
                    f"目标类型: {request.target_type}"
                ),
            },
        ]
        text = await call_llm(messages, temperature=0.2, max_tokens=800)

        brief = self._parse_brief(text, request)
        return brief, int((time.time() - start) * 1000)

    def _parse_brief(self, llm_text: str, request: InvestigationRequest) -> Brief:
        """解析 LLM 输出为 Brief，失败时用默认值"""
        target_type_str = (
            request.target_type.value
            if hasattr(request.target_type, "value")
            else str(request.target_type)
        )
        default_brief = Brief(
            target_type=target_type_str,
            name=request.query,
            aliases=[],
            known_clues={},
            coverage_dimensions=list(DEFAULT_DIMENSIONS),
            confidence_threshold=0.7,
        )
        if not llm_text:
            return default_brief

        try:
            data = json.loads(llm_text)
        except json.JSONDecodeError:
            # 尝试提取 JSON
            data = self._extract_json(llm_text)
            if data is None:
                return default_brief

        return Brief(
            target_type=data.get("target_type", target_type_str),
            name=data.get("name", request.query),
            aliases=data.get("aliases", []),
            known_clues=data.get("known_clues", {}),
            coverage_dimensions=data.get("coverage_dimensions", list(DEFAULT_DIMENSIONS))
            or list(DEFAULT_DIMENSIONS),
            confidence_threshold=float(data.get("confidence_threshold", 0.7)),
        )

    def _extract_json(self, text: str) -> Dict[str, Any]:
        """从文本中提取 JSON"""
        if "```" in text:
            parts = text.split("```")
            for i in range(1, len(parts), 2):
                block = parts[i]
                if block.startswith("json"):
                    block = block[4:]
                try:
                    return json.loads(block.strip())
                except json.JSONDecodeError:
                    continue
        first = text.find("{")
        last = text.rfind("}")
        if 0 <= first < last:
            try:
                return json.loads(text[first:last + 1])
            except json.JSONDecodeError:
                pass
        return {}

    # ============================================
    # 阶段 2 + 3：Research + Reflect
    # ============================================
    async def _research_with_reflect(
        self,
        query: str,
        brief: Brief,
        case_id: str,
    ) -> Tuple[Dict[str, SubAgentResult], str, int]:
        """执行 Research 阶段，并按需补刀"""
        start = time.time()
        sub_results: Dict[str, SubAgentResult] = {}

        # 根据覆盖维度选择 Agent
        agent_names = self._select_agents(brief.coverage_dimensions)

        # 第一轮 Research
        await self._run_agents(query, case_id, agent_names, sub_results)

        # Reflect + 补刀
        reflection = ""
        for round_idx in range(MAX_REFLECTION_ROUNDS):
            sufficient, missing, reason = await self._reflect(brief, sub_results)
            reflection = json.dumps({
                "round": round_idx + 1,
                "sufficient": sufficient,
                "missing": missing,
                "reason": reason,
            }, ensure_ascii=False)
            if sufficient:
                break
            # 补刀：对缺失维度再次执行
            extra_agents = self._select_agents(missing)
            if not extra_agents:
                break
            await self._run_agents(query, case_id, extra_agents, sub_results)

        return sub_results, reflection, int((time.time() - start) * 1000)

    def _select_agents(self, dimensions: List[str]) -> List[str]:
        """根据维度选择 Agent 名称（去重）"""
        names = []
        seen = set()
        for dim in dimensions:
            name = self.dimension_map.get(dim)
            if name and name not in seen:
                seen.add(name)
                names.append(name)
        return names

    async def _run_agents(
        self,
        query: str,
        case_id: str,
        agent_names: List[str],
        sub_results: Dict[str, SubAgentResult],
    ) -> None:
        """并发执行 Agent，结果写入 sub_results"""
        tasks = []
        names = []
        for name in agent_names:
            agent = AGENT_REGISTRY.get(name)
            if agent is None:
                continue
            tasks.append(self._run_one_agent(agent, query, case_id))
            names.append(name)

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for name, res in zip(names, results):
            if isinstance(res, Exception):
                sub_results[name] = SubAgentResult(
                    agent_name=name,
                    status="fail",
                    summary="",
                    raw_findings=[],
                    errors=[f"Agent 执行异常: {res}"],
                )
            elif isinstance(res, SubAgentResult):
                sub_results[name] = res

    async def _run_one_agent(self, agent, query: str, case_id: str) -> SubAgentResult:
        """执行单个 Agent，带超时"""
        try:
            return await asyncio.wait_for(
                agent.run(query, case_id),
                timeout=SUB_AGENT_TIMEOUT,
            )
        except asyncio.TimeoutError:
            return SubAgentResult(
                agent_name=agent.name,
                status="fail",
                summary="",
                raw_findings=[],
                errors=["Agent 执行超时"],
            )
        except Exception as e:
            return SubAgentResult(
                agent_name=agent.name,
                status="fail",
                summary="",
                raw_findings=[],
                errors=[f"Agent 异常: {e}"],
            )

    async def _reflect(
        self,
        brief: Brief,
        sub_results: Dict[str, SubAgentResult],
    ) -> Tuple[bool, List[str], str]:
        """LLM 审查覆盖度"""
        summaries = {
            name: res.summary[:500]
            for name, res in sub_results.items()
        }
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个 OSINT 调查审查员。请评估当前调查覆盖度是否足够。"
                    "输出 JSON：{\"sufficient\": bool, \"missing\": [\"缺失维度\"], \"reason\": \"简短理由\"}。"
                    "可选维度：账号/邮箱/泄露/域名/人脸/ClearWeb。只输出 JSON。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Brief: {json.dumps(brief.model_dump(), ensure_ascii=False)}\n\n"
                    f"各线摘要:\n{json.dumps(summaries, ensure_ascii=False, indent=2)}"
                ),
            },
        ]
        text = await call_llm(messages, temperature=0.2, max_tokens=500)
        if not text:
            return True, [], "LLM 不可用，跳过反思"

        data = self._extract_json(text)
        if data is None:
            return True, [], "无法解析反思结果"
        return (
            bool(data.get("sufficient", True)),
            list(data.get("missing", [])),
            str(data.get("reason", "")),
        )

    # ============================================
    # 阶段 4：Resolve — PersonResolver 跨源实体消歧
    # ============================================
    async def _resolve(
        self,
        sub_results: Dict[str, SubAgentResult],
    ) -> List[Dict[str, Any]]:
        """PersonResolver 跨源实体消歧 + Neo4j 图谱写入

        将各 Sub-Agent 的原始发现转换为 OSINTRecord，
        交给 PersonResolver 聚类，结果写入 Neo4j。
        PersonResolver 不可用时返回空列表（降级）。
        """
        resolver = self._get_person_resolver()
        if resolver is None:
            return []

        try:
            # 将 Sub-Agent 结果转换为 OSINTRecord
            from .services.person_resolver import OSINTRecord
            records: List[OSINTRecord] = []
            for agent_name, result in sub_results.items():
                if not isinstance(result, SubAgentResult):
                    continue
                for finding in result.raw_findings:
                    if not isinstance(finding, dict):
                        continue
                    rec = OSINTRecord(
                        source=agent_name,
                        site=finding.get("site", finding.get("platform", "")),
                        username=finding.get("username", finding.get("site", "")),
                        email=finding.get("email", ""),
                        realname=finding.get("realname", finding.get("name", "")),
                        location=finding.get("location", ""),
                        avatar_url=finding.get("avatar_url", finding.get("url", "")),
                        timestamp=finding.get("timestamp", ""),
                        extra={k: v for k, v in finding.items()
                               if k not in ("site", "platform", "username", "email",
                                            "realname", "name", "location",
                                            "avatar_url", "url", "timestamp")},
                    )
                    records.append(rec)

            if not records:
                return []

            clusters = await resolver.resolve(records)
            # 转为可序列化的 dict
            return [
                {
                    "person_id": c.person_id,
                    "confidence": c.confidence,
                    "matched_by": c.matched_by or [],
                    "record_count": len(c.records),
                    "sources": list({r.source for r in c.records}),
                    "names": list({r.realname for r in c.records if r.realname}),
                    "emails": list({r.email for r in c.records if r.email}),
                    "usernames": list({r.username for r in c.records if r.username}),
                }
                for c in clusters
            ]
        except Exception as e:
            print(f"[sentinel] PersonResolver 执行失败（降级）: {e}")
            return []

    # ============================================
    # 阶段 5：Write — Writer 服务生成报告
    # ============================================
    async def _write(
        self,
        brief: Brief,
        sub_results: Dict[str, SubAgentResult],
        person_clusters: List[Dict[str, Any]] = None,
    ) -> Tuple[str, int]:
        """生成结构化 Markdown 报告

        优先使用 Writer 服务（Qwen3-32B GPU），
        不可用时回退到通过统一后端调用 LM Studio。
        """
        start = time.time()
        summaries = {
            name: {
                "status": res.status,
                "summary": res.summary[:1000],
                "errors": res.errors,
            }
            for name, res in sub_results.items()
        }

        # 尝试使用 Writer 服务（多 LLM 架构）
        writer = self._get_writer()
        if writer is not None:
            try:
                text = await writer.generate_report(
                    brief.model_dump(),
                    summaries,
                    person_clusters or [],
                )
                if text:
                    return text, int((time.time() - start) * 1000)
            except Exception as e:
                print(f"[sentinel] Writer 服务失败（回退）: {e}")

        # 回退：通过统一后端调用 LM Studio
        messages = [
            {
                "role": "system",
                "content": (
                    "你是一个 OSINT 情报分析师。请根据 Brief 和各线摘要，"
                    "输出结构化画像 Markdown 报告。"
                    "包含以下小节（如无相关数据则省略）：\n"
                    "## 身份\n## 关联账号\n## 组织\n## 泄露\n## 人脸\n## 时间线\n## 置信度\n## 引用来源\n"
                    "在报告末尾标注置信度（0-1）和数据来源列表。"
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Brief:\n{json.dumps(brief.model_dump(), ensure_ascii=False, indent=2)}\n\n"
                    f"各线摘要:\n{json.dumps(summaries, ensure_ascii=False, indent=2)}"
                    + (f"\n\nPersonResolver 聚类:\n{json.dumps(person_clusters, ensure_ascii=False, indent=2)}"
                       if person_clusters else "")
                ),
            },
        ]
        text = await call_llm(
            messages,
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
        )
        if not text:
            text = self._fallback_report(brief, sub_results)
        return text, int((time.time() - start) * 1000)

    def _fallback_report(
        self,
        brief: Brief,
        sub_results: Dict[str, SubAgentResult],
    ) -> str:
        """LLM 不可用时的降级报告"""
        lines = [
            f"# SENTINEL 调查报告",
            "",
            f"**目标**: {brief.name}",
            f"**类型**: {brief.target_type}",
            f"**别名**: {', '.join(brief.aliases) if brief.aliases else '无'}",
            "",
            "## 各线结果摘要",
            "",
        ]
        if not sub_results:
            lines.append("（无可用结果）")
        for name, res in sub_results.items():
            lines.append(f"### {name}")
            lines.append(f"- 状态: {res.status}")
            lines.append(f"- 耗时: {res.duration_ms}ms")
            if res.errors:
                lines.append(f"- 错误: {', '.join(res.errors)}")
            lines.append("")
        lines.append(f"## 置信度\n\n{brief.confidence_threshold}")
        return "\n".join(lines)
