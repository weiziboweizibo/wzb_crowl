"""泄露库查询客户端

dump-hub: Elasticsearch 泄露库前端 (http://localhost:8001)
Leaky: stealer logs MongoDB UI (http://localhost:8002)
"""
import logging
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)


class LeakLookupClient:
    """泄露库查询客户端

    查询 dump-hub（ES 泄露库）和 Leaky（stealer logs），
    合并结果并按 source_breach 去重。
    所有查询超时 30s，服务不可用时返回空结果。
    """

    def __init__(
        self,
        dump_hub_url: str = "http://localhost:8001",
        leaky_url: str = "http://localhost:8002",
    ):
        self.dump_hub_url = dump_hub_url.rstrip("/")
        self.leaky_url = leaky_url.rstrip("/")
        self._timeout = httpx.Timeout(30.0)

    async def search_email(self, email: str) -> dict:
        """查询邮箱在泄露库中的记录

        Args:
            email: 要查询的邮箱地址

        Returns:
            {"email": str, "breaches": [...], "plaintext_count": int, "total_count": int}
        """
        result = {
            "email": email,
            "breaches": [],
            "plaintext_count": 0,
            "total_count": 0,
        }
        seen_breaches = set()

        # 查询 dump-hub
        dh_findings = await self._query_dump_hub(
            {"email": email}, size=100
        )
        for item in dh_findings:
            breach = item.get("source_breach") or item.get("breach", "unknown")
            if breach not in seen_breaches:
                seen_breaches.add(breach)
                result["breaches"].append({
                    "source": "dump_hub",
                    "breach": breach,
                    "email": item.get("email", email),
                    "password_hash": item.get("password_hash", ""),
                    "password_plain": item.get("password_plain", ""),
                    "extra": {
                        k: v
                        for k, v in item.items()
                        if k not in (
                            "source_breach",
                            "breach",
                            "email",
                            "password_hash",
                            "password_plain",
                        )
                    },
                })
                if item.get("password_plain"):
                    result["plaintext_count"] += 1

        # 查询 Leaky
        leaky_findings = await self._query_leaky({"email": email})
        for item in leaky_findings:
            breach = (
                item.get("source_breach")
                or item.get("breach")
                or item.get("stealer_family", "leaky")
            )
            breach_key = f"leaky_{breach}"
            if breach_key not in seen_breaches:
                seen_breaches.add(breach_key)
                result["breaches"].append({
                    "source": "leaky",
                    "breach": breach,
                    "email": item.get("email", email),
                    "password_hash": item.get("password_hash", ""),
                    "password_plain": item.get("password_plain", ""),
                    "extra": {
                        k: v
                        for k, v in item.items()
                        if k not in (
                            "source_breach",
                            "breach",
                            "email",
                            "password_hash",
                            "password_plain",
                            "stealer_family",
                        )
                    },
                })
                if item.get("password_plain"):
                    result["plaintext_count"] += 1

        result["total_count"] = len(result["breaches"])
        return result

    async def search_username(self, username: str) -> dict:
        """查询用户名在泄露库中的记录

        Args:
            username: 要查询的用户名

        Returns:
            {"username": str, "breaches": [...], "total_count": int}
        """
        result = {
            "username": username,
            "breaches": [],
            "total_count": 0,
        }
        seen_breaches = set()

        # 查询 dump-hub
        dh_findings = await self._query_dump_hub(
            {"username": username}, size=100
        )
        for item in dh_findings:
            breach = item.get("source_breach") or item.get("breach", "unknown")
            if breach not in seen_breaches:
                seen_breaches.add(breach)
                result["breaches"].append({
                    "source": "dump_hub",
                    "breach": breach,
                    "username": item.get("username", username),
                    "email": item.get("email", ""),
                    "password_hash": item.get("password_hash", ""),
                    "extra": item,
                })

        # 查询 Leaky
        leaky_findings = await self._query_leaky({"username": username})
        for item in leaky_findings:
            breach = (
                item.get("source_breach")
                or item.get("breach")
                or item.get("stealer_family", "leaky")
            )
            breach_key = f"leaky_{breach}"
            if breach_key not in seen_breaches:
                seen_breaches.add(breach_key)
                result["breaches"].append({
                    "source": "leaky",
                    "breach": breach,
                    "username": item.get("username", username),
                    "email": item.get("email", ""),
                    "password_hash": item.get("password_hash", ""),
                    "extra": item,
                })

        result["total_count"] = len(result["breaches"])
        return result

    async def search_domain(self, domain: str) -> dict:
        """按域名查询泄露的邮箱列表

        Args:
            domain: 要查询的域名

        Returns:
            {"domain": str, "emails": [...], "total_count": int}
        """
        result = {"domain": domain, "emails": [], "total_count": 0}
        seen_emails = set()

        # 查询 dump-hub
        dh_findings = await self._query_dump_hub(
            {"domain": domain}, size=500
        )
        for item in dh_findings:
            email = item.get("email", "")
            if email and email not in seen_emails:
                seen_emails.add(email)
                result["emails"].append({
                    "email": email,
                    "breach": item.get("source_breach", ""),
                    "source": "dump_hub",
                })

        # 查询 Leaky
        leaky_findings = await self._query_leaky({"domain": domain})
        for item in leaky_findings:
            email = item.get("email", "")
            if email and email not in seen_emails:
                seen_emails.add(email)
                result["emails"].append({
                    "email": email,
                    "breach": item.get("source_breach", ""),
                    "source": "leaky",
                })

        result["total_count"] = len(result["emails"])
        return result

    async def get_stats(self) -> dict:
        """获取泄露库统计信息

        Returns:
            {"total_records": int, "by_breach": {...}, "sources": [...]}
        """
        result = {
            "total_records": 0,
            "by_breach": {},
            "sources": [],
        }

        # dump-hub stats
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(f"{self.dump_hub_url}/api/stats")
                if resp.status_code == 200:
                    data = resp.json()
                    result["total_records"] += data.get("total", 0)
                    by_breach = data.get("by_breach", {})
                    if isinstance(by_breach, dict):
                        result["by_breach"].update(by_breach)
                    result["sources"].append("dump_hub")
        except Exception as e:
            logger.warning(f"dump-hub stats 查询失败: {e}")

        # Leaky stats
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.get(f"{self.leaky_url}/api/stats")
                if resp.status_code == 200:
                    data = resp.json()
                    result["total_records"] += data.get("total", 0)
                    by_breach = data.get("by_breach", {})
                    if isinstance(by_breach, dict):
                        result["by_breach"].update(by_breach)
                    result["sources"].append("leaky")
        except Exception as e:
            logger.warning(f"Leaky stats 查询失败: {e}")

        return result

    # ============================================
    # 内部查询方法
    # ============================================
    async def _query_dump_hub(
        self, query: dict, size: int = 100
    ) -> List[Dict[str, Any]]:
        """查询 dump-hub API

        POST /api/search {"query": {...}, "size": N}
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.dump_hub_url}/api/search",
                    json={"query": query, "size": size},
                )
                if resp.status_code != 200:
                    logger.warning(
                        f"dump-hub 返回 {resp.status_code}"
                    )
                    return []
                data = resp.json()
                # 结果可能在 hits/results/items 字段中
                if isinstance(data, list):
                    return data
                return (
                    data.get("results")
                    or data.get("hits")
                    or data.get("items")
                    or []
                )
        except Exception as e:
            logger.warning(f"dump-hub 查询失败: {e}")
            return []

    async def _query_leaky(self, query: dict) -> List[Dict[str, Any]]:
        """查询 Leaky API

        POST /api/search {"email": "...", "username": "...", "domain": "..."}
        """
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                resp = await client.post(
                    f"{self.leaky_url}/api/search",
                    json=query,
                )
                if resp.status_code != 200:
                    logger.warning(f"Leaky 返回 {resp.status_code}")
                    return []
                data = resp.json()
                if isinstance(data, list):
                    return data
                return (
                    data.get("results")
                    or data.get("logs")
                    or data.get("items")
                    or []
                )
        except Exception as e:
            logger.warning(f"Leaky 查询失败: {e}")
            return []
