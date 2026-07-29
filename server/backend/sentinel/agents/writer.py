"""Writer 服务 — Qwen3-32B 报告合成

接收 Brief + 各线 SubAgentResult 摘要 + PersonResolver 聚类结果，
生成结构化 Markdown 画像报告，含句子级 citation 和置信度。
"""
import json
import logging
from typing import Any, Dict, List, Optional

from ..services.llm_clients import LLMClient

logger = logging.getLogger(__name__)


class WriterService:
    """报告合成服务

    使用 Qwen3-32B（GPU, port 8005）将调查结果合成为结构化 Markdown 报告。
    LLM 不可用时返回降级报告（格式化 brief + 摘要）。
    """

    def __init__(self):
        self.llm = LLMClient()

    async def generate_report(
        self,
        brief: dict,
        sub_results: dict,
        person_clusters: list = None,
    ) -> str:
        """生成结构化 Markdown 画像报告

        Args:
            brief: 调查规划摘要（Brief 的 dict 形式）
            sub_results: 各 Sub-Agent 的结果 {agent_name: SubAgentResult.summary}
            person_clusters: PersonResolver 聚类结果

        Returns:
            Markdown 格式的画像报告字符串
        """
        system_prompt = (
            "你是一名资深 OSINT 情报分析师，擅长将多源调查结果综合为结构化人物画像报告。"
            "报告必须包含以下章节（按顺序）：\n"
            "## 身份 — 目标人物的基本身份信息\n"
            "## 关联账号 — 各平台账号及链接\n"
            "## 组织 — 所属组织/公司\n"
            "## 泄露 — 数据泄露记录\n"
            "## 人脸 — 人脸识别结果\n"
            "## 时间线 — 关键事件时间线\n"
            "## 置信度 — 整体置信度评估（0-1）\n"
            "## 引用来源 — 数据来源列表\n\n"
            "要求：\n"
            "1. 每条关键信息后用 [来源:xxx] 标注引用来源\n"
            "2. 不确定的信息标注（低置信度）\n"
            "3. 末尾给出整体置信度（0-1 的浮点数）\n"
            "4. 输出纯 Markdown，不要包裹在代码块中"
        )

        brief_text = self._format_brief(brief)
        results_text = self._format_sub_results(sub_results)
        clusters_text = self._format_clusters(person_clusters)

        user_prompt = (
            f"# 调查规划\n{brief_text}\n\n"
            f"# 各线调查结果摘要\n{results_text}\n\n"
            f"# 人物聚类结果\n{clusters_text}\n\n"
            "请基于以上信息生成完整的结构化 Markdown 画像报告。"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            report = await self.llm.chat(
                "writer", messages, temperature=0.5, max_tokens=4000
            )
            if report and report.strip():
                return report.strip()
            logger.warning("Writer LLM 返回空，使用降级报告")
            return self._degraded_report(brief, sub_results, person_clusters)
        except Exception as e:
            logger.warning(f"Writer LLM 调用失败，使用降级报告: {e}")
            return self._degraded_report(brief, sub_results, person_clusters)

    async def generate_executive_summary(self, full_report: str) -> str:
        """生成 200 字以内的执行摘要

        使用 14B 模型（CPU, port 8006）而非 32B，用于快速预览。
        """
        if not full_report:
            return ""

        messages = [
            {
                "role": "system",
                "content": (
                    "你是情报分析助手。请将以下完整画像报告浓缩为一段不超过 200 字的执行摘要，"
                    "突出最关键的发现（身份、核心账号、重大泄露、置信度）。"
                    "只输出摘要文本，不要标题或额外格式。"
                ),
            },
            {"role": "user", "content": full_report[:6000]},
        ]

        try:
            summary = await self.llm.chat(
                "supervisor", messages, temperature=0.3, max_tokens=300
            )
            if summary and summary.strip():
                return summary.strip()
            return full_report[:200]
        except Exception as e:
            logger.warning(f"执行摘要生成失败，使用截取降级: {e}")
            return full_report[:200]

    # ============================================
    # 格式化辅助
    # ============================================
    def _format_brief(self, brief: dict) -> str:
        """格式化 brief 为可读文本"""
        if not brief:
            return "（无规划信息）"
        lines = []
        lines.append(f"- 目标类型: {brief.get('target_type', '未知')}")
        lines.append(f"- 名称: {brief.get('name', '未知')}")
        aliases = brief.get("aliases", [])
        if aliases:
            lines.append(f"- 别名: {', '.join(aliases)}")
        known = brief.get("known_clues", {})
        if known:
            lines.append(f"- 已知线索: {json.dumps(known, ensure_ascii=False)}")
        dims = brief.get("coverage_dimensions", [])
        if dims:
            lines.append(f"- 覆盖维度: {', '.join(dims)}")
        lines.append(f"- 置信度阈值: {brief.get('confidence_threshold', 0.7)}")
        return "\n".join(lines)

    def _format_sub_results(self, sub_results: dict) -> str:
        """格式化各线结果摘要"""
        if not sub_results:
            return "（无调查结果）"
        lines = []
        for agent_name, result in sub_results.items():
            if isinstance(result, str):
                lines.append(f"### {agent_name}\n{result}")
            elif isinstance(result, dict):
                summary = result.get(
                    "summary", json.dumps(result, ensure_ascii=False)
                )
                lines.append(f"### {agent_name}\n{summary}")
            else:
                # SubAgentResult 对象
                summary = getattr(result, "summary", str(result))
                status = getattr(result, "status", "unknown")
                lines.append(f"### {agent_name} (状态: {status})\n{summary}")
        return "\n\n".join(lines)

    def _format_clusters(self, person_clusters: list) -> str:
        """格式化人物聚类结果"""
        if not person_clusters:
            return "（无聚类结果）"
        lines = []
        for i, cluster in enumerate(person_clusters):
            pid = getattr(cluster, "person_id", f"cluster_{i}")
            conf = getattr(cluster, "confidence", 0.0)
            matched = getattr(cluster, "matched_by", [])
            records = getattr(cluster, "records", [])
            lines.append(f"#### 人物 {pid}")
            lines.append(f"- 置信度: {conf}")
            lines.append(
                f"- 匹配方式: {', '.join(matched) if matched else '未知'}"
            )
            lines.append(f"- 关联记录数: {len(records)}")
            # 提取关键信息
            emails = set()
            usernames = set()
            sites = set()
            for rec in records:
                if getattr(rec, "email", None):
                    emails.add(rec.email)
                if getattr(rec, "username", None):
                    usernames.add(rec.username)
                if getattr(rec, "site", None):
                    sites.add(rec.site)
            if emails:
                lines.append(f"- 邮箱: {', '.join(list(emails)[:5])}")
            if usernames:
                lines.append(f"- 用户名: {', '.join(list(usernames)[:5])}")
            if sites:
                lines.append(f"- 站点: {', '.join(list(sites)[:5])}")
        return "\n\n".join(lines)

    def _degraded_report(
        self,
        brief: dict,
        sub_results: dict,
        person_clusters: list,
    ) -> str:
        """降级报告：LLM 不可用时格式化输出"""
        lines = ["# SENTINEL-OSINT 画像报告（降级模式）", ""]
        lines.append("> 注：LLM 服务不可用，以下为原始数据格式化输出。")
        lines.append("")
        lines.append("## 身份")
        if brief:
            lines.append(f"- 名称: {brief.get('name', '未知')}")
            lines.append(f"- 类型: {brief.get('target_type', '未知')}")
            aliases = brief.get("aliases", [])
            if aliases:
                lines.append(f"- 别名: {', '.join(aliases)}")
        lines.append("")
        lines.append("## 关联账号")
        if sub_results:
            for agent_name, result in sub_results.items():
                summary = (
                    result
                    if isinstance(result, str)
                    else getattr(result, "summary", str(result))
                )
                lines.append(f"### {agent_name}")
                lines.append(summary or "（无结果）")
                lines.append("")
        else:
            lines.append("（无账号信息）")
        lines.append("")
        lines.append("## 组织")
        lines.append("（需 LLM 分析）")
        lines.append("")
        lines.append("## 泄露")
        lines.append("（需 LLM 分析）")
        lines.append("")
        lines.append("## 人脸")
        lines.append("（需 LLM 分析）")
        lines.append("")
        lines.append("## 时间线")
        lines.append("（需 LLM 分析）")
        lines.append("")
        lines.append("## 置信度")
        conf = 0.0
        if person_clusters:
            confs = [getattr(c, "confidence", 0.0) for c in person_clusters]
            conf = max(confs) if confs else 0.0
        lines.append(f"整体置信度: {conf}（降级模式，未经 LLM 综合评估）")
        lines.append("")
        lines.append("## 引用来源")
        sources = []
        if sub_results:
            for agent_name in sub_results:
                sources.append(agent_name)
        if person_clusters:
            for c in person_clusters:
                for rec in getattr(c, "records", []):
                    src = getattr(rec, "source", "")
                    if src and src not in sources:
                        sources.append(src)
        if sources:
            for s in sources:
                lines.append(f"- {s}")
        else:
            lines.append("（无来源）")
        return "\n".join(lines)
