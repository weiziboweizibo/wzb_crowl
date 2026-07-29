"""SENTINEL-OSINT 工具封装

Linux 服务器环境，直接调用命令行 OSINT 工具。
所有工具返回统一结构：{"tool", "target", "findings", "error", "duration_ms"}
工具不可用时优雅降级，不抛异常。
"""
import asyncio
import json
import shutil
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from .config import SEARXNG_URL, TOOL_TIMEOUT


# ============================================
# 基类
# ============================================
class OSINTTool:
    """OSINT 工具基类"""

    name: str = "base"
    description: str = "OSINT 工具基类"
    # 命令行工具的可执行文件名（用于 shutil.which 检查）
    cmd_name: str = ""

    def _check_available(self) -> bool:
        """检查命令是否可用"""
        if not self.cmd_name:
            return False
        return shutil.which(self.cmd_name) is not None

    async def _run_subprocess(self, cmd: List[str], timeout: int = TOOL_TIMEOUT) -> str:
        """执行命令，捕获 stdout/stderr，超时处理

        返回 stdout 字符串。失败时返回空字符串。
        """
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(), timeout=timeout
                )
                return stdout_bytes.decode("utf-8", errors="ignore")
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                return ""
        except Exception:
            return ""

    async def _http_get(self, url: str, timeout: int = TOOL_TIMEOUT) -> Optional[str]:
        """同步 HTTP GET（用线程包装）"""
        def _fetch() -> Optional[str]:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "SENTINEL-OSINT/1.0"}
                )
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return resp.read().decode("utf-8", errors="ignore")
            except Exception:
                return None
        return await asyncio.to_thread(_fetch)

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        """执行工具（子类实现）"""
        raise NotImplementedError


# ============================================
# MaigretTool — 账号搜索
# ============================================
class MaigretTool(OSINTTool):
    name = "maigret"
    description = "在数百个社交网站上搜索用户名"
    cmd_name = "maigret"

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        if not self._check_available():
            result["error"] = f"工具 {self.cmd_name} 未安装"
            result["duration_ms"] = int((time.time() - start) * 1000)
            return result

        # maigret 输出 JSON 到指定文件
        cmd = [
            self.cmd_name,
            target,
            "--json",
            "--no-color",
            "--timeout", "10",
        ]
        stdout = await self._run_subprocess(cmd, timeout=timeout)
        findings = self._parse_output(stdout)
        result["findings"] = findings
        result["duration_ms"] = int((time.time() - start) * 1000)
        return result

    def _parse_output(self, stdout: str) -> List[Dict[str, Any]]:
        """解析 maigret 输出，提取找到的站点"""
        findings = []
        if not stdout:
            return findings
        # maigret 可能输出多行 JSON，或一个 JSON 对象
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError:
            # 尝试解析多行 JSON
            for line in stdout.strip().split("\n"):
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        data = obj
                        break
                except json.JSONDecodeError:
                    continue
            else:
                return findings

        if isinstance(data, dict):
            # maigret 的结果格式：sites 字典
            sites = data.get("sites", {})
            if isinstance(sites, dict):
                for site_name, site_data in sites.items():
                    if isinstance(site_data, dict):
                        status = site_data.get("status", "")
                        if status in ("found", "claimed"):
                            findings.append({
                                "site": site_name,
                                "url": site_data.get("url", ""),
                                "status": status,
                            })
            else:
                # 直接遍历顶层字典
                for key, val in data.items():
                    if isinstance(val, dict) and val.get("status") in ("found", "claimed"):
                        findings.append({
                            "site": key,
                            "url": val.get("url", ""),
                            "status": val.get("status"),
                        })
        return findings


# ============================================
# SherlockTool — 账号搜索
# ============================================
class SherlockTool(OSINTTool):
    name = "sherlock"
    description = "在社交网站上搜索用户名"
    cmd_name = "sherlock"

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        if not self._check_available():
            result["error"] = f"工具 {self.cmd_name} 未安装"
            result["duration_ms"] = int((time.time() - start) * 1000)
            return result

        cmd = [
            self.cmd_name,
            target,
            "--json",
            "--timeout", "10",
            "--print-found",
        ]
        stdout = await self._run_subprocess(cmd, timeout=timeout)
        findings = self._parse_output(stdout)
        result["findings"] = findings
        result["duration_ms"] = int((time.time() - start) * 1000)
        return result

    def _parse_output(self, stdout: str) -> List[Dict[str, Any]]:
        """解析 sherlock 输出"""
        findings = []
        if not stdout:
            return findings
        # sherlock 输出每行一个 JSON
        for line in stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    findings.append({
                        "site": obj.get("site", obj.get("name", "")),
                        "url": obj.get("url", ""),
                        "status": obj.get("status", "found"),
                    })
            except json.JSONDecodeError:
                continue
        return findings


# ============================================
# HoleheTool — 邮箱注册平台查询
# ============================================
class HoleheTool(OSINTTool):
    name = "holehe"
    description = "查询邮箱在哪些平台注册"
    cmd_name = "holehe"

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        if not self._check_available():
            result["error"] = f"工具 {self.cmd_name} 未安装"
            result["duration_ms"] = int((time.time() - start) * 1000)
            return result

        cmd = [self.cmd_name, target]
        stdout = await self._run_subprocess(cmd, timeout=timeout)
        findings = self._parse_output(stdout)
        result["findings"] = findings
        result["duration_ms"] = int((time.time() - start) * 1000)
        return result

    def _parse_output(self, stdout: str) -> List[Dict[str, Any]]:
        """解析 holehe 的 stdout，提取注册平台"""
        findings = []
        if not stdout:
            return findings
        # holehe 输出格式：
        # [+] email@example.com is registered on:
        #  - Platform1
        #  - Platform2
        # [-] email@example.com is not registered on:
        #  - Platform3
        lines = stdout.split("\n")
        in_registered = False
        for line in lines:
            line = line.strip()
            if "[+]" in line and "registered" in line.lower():
                in_registered = True
                continue
            elif "[-]" in line and "not registered" in line.lower():
                in_registered = False
                continue
            elif in_registered and line.startswith("-"):
                platform = line.lstrip("-").strip()
                if platform:
                    findings.append({"platform": platform})
        return findings


# ============================================
# HarvesterTool — 域名信息收集
# ============================================
class HarvesterTool(OSINTTool):
    name = "theharvester"
    description = "域名信息收集（邮箱/子域名/IP）"
    cmd_name = "theHarvester"

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        if not self._check_available():
            result["error"] = f"工具 {self.cmd_name} 未安装"
            result["duration_ms"] = int((time.time() - start) * 1000)
            return result

        cmd = [self.cmd_name, "-d", target, "-b", "all"]
        stdout = await self._run_subprocess(cmd, timeout=timeout)
        findings = self._parse_output(stdout)
        result["findings"] = findings
        result["duration_ms"] = int((time.time() - start) * 1000)
        return result

    def _parse_output(self, stdout: str) -> List[Dict[str, Any]]:
        """解析 theHarvester 输出"""
        findings = []
        if not stdout:
            return findings
        current_section = None
        for line in stdout.split("\n"):
            line = line.strip()
            if not line:
                continue
            lower = line.lower()
            if "emails" in lower or "email" in lower and ":" in lower:
                current_section = "email"
                continue
            elif "hosts" in lower or "subdomains" in lower and ":" in lower:
                current_section = "host"
                continue
            elif "ips" in lower or "ip" in lower and ":" in lower:
                current_section = "ip"
                continue
            # 数据行
            if current_section and ":" in line:
                parts = line.split(":", 1)
                if len(parts) == 2:
                    val = parts[1].strip()
                    if val:
                        findings.append({"type": current_section, "value": val})
            elif current_section and line and not line.endswith(":"):
                findings.append({"type": current_section, "value": line})
        return findings


# ============================================
# SearXNGSearchTool — SearXNG 元搜索
# ============================================
class SearXNGSearchTool(OSINTTool):
    name = "searxng"
    description = "SearXNG 元搜索引擎查询"
    cmd_name = ""  # 不是命令行工具，通过 HTTP 调用

    def __init__(self, base_url: str = SEARXNG_URL):
        self.base_url = base_url.rstrip("/")

    def _check_available(self) -> bool:
        """SearXNG 通过 HTTP 健康检查"""
        return True  # 实际可用性在 run 时检查

    async def run(
        self,
        target: str,
        timeout: int = TOOL_TIMEOUT,
        categories: str = "general",
        language: str = "all",
        time_range: str = "",
        max_results: int = 20,
    ) -> Dict[str, Any]:
        """SearXNG 搜索

        参数：
            target: 搜索查询
            categories: 搜索类别（general/images/news/it 等）
            language: 语言（all/zh-CN/en 等）
            time_range: 时间范围（day/month/year，空字符串=不限）
            max_results: 最大结果数
        """
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        params = {
            "q": target,
            "format": "json",
            "categories": categories,
            "language": language,
        }
        if time_range:
            params["time_range"] = time_range

        url = f"{self.base_url}/search?{urllib.parse.urlencode(params)}"
        text = await self._http_get(url, timeout=timeout)
        result["duration_ms"] = int((time.time() - start) * 1000)
        if text is None:
            result["error"] = f"SearXNG 不可达: {self.base_url}"
            return result

        try:
            data = json.loads(text)
            results = data.get("results", [])
            for item in results[:max_results]:
                findings_item = {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("content", ""),
                    "engine": item.get("engine", ""),
                }
                result["findings"].append(findings_item)
        except json.JSONDecodeError:
            result["error"] = "SearXNG 返回非法 JSON"
        return result


# ============================================
# WaybackTool — Wayback Machine 历史快照
# ============================================
class WaybackTool(OSINTTool):
    name = "wayback"
    description = "Wayback Machine 历史快照查询"
    cmd_name = ""

    async def run(self, target: str, timeout: int = TOOL_TIMEOUT) -> Dict[str, Any]:
        start = time.time()
        result = {
            "tool": self.name,
            "target": target,
            "findings": [],
            "error": None,
            "duration_ms": 0,
        }
        # 确保目标包含协议
        url_target = target
        if not url_target.startswith("http"):
            url_target = f"http://{url_target}"

        api_url = f"http://archive.org/wayback/available?url={urllib.parse.quote(url_target)}"
        text = await self._http_get(api_url, timeout=timeout)
        result["duration_ms"] = int((time.time() - start) * 1000)
        if text is None:
            result["error"] = "Wayback Machine 不可达"
            return result

        try:
            data = json.loads(text)
            snapshot = data.get("archived_snapshots", {}).get("closest", {})
            if snapshot:
                result["findings"].append({
                    "url": snapshot.get("url", ""),
                    "timestamp": snapshot.get("timestamp", ""),
                    "status": snapshot.get("status", ""),
                    "available": snapshot.get("available", False),
                })
        except json.JSONDecodeError:
            result["error"] = "Wayback 返回非法 JSON"
        return result


# ============================================
# 工具注册表
# ============================================
def _build_registry() -> Dict[str, OSINTTool]:
    """构建工具注册表"""
    return {
        "maigret": MaigretTool(),
        "sherlock": SherlockTool(),
        "holehe": HoleheTool(),
        "theharvester": HarvesterTool(),
        "searxng": SearXNGSearchTool(),
        "wayback": WaybackTool(),
    }


TOOL_REGISTRY: Dict[str, OSINTTool] = _build_registry()


def get_tool(name: str) -> Optional[OSINTTool]:
    """获取工具实例"""
    return TOOL_REGISTRY.get(name)


def list_tools() -> List[Dict[str, Any]]:
    """列出所有工具及可用性"""
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "available": tool._check_available(),
        }
        for tool in TOOL_REGISTRY.values()
    ]
