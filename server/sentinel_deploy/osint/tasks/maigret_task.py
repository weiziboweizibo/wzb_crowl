"""Maigret Task — 用户名枚举

在 3000+ 社交网站上搜索用户名。
封装为 Celery Task，支持异步执行和重试。
"""
import json
import logging

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name='tasks.maigret_task.run')
def run_maigret(self, username: str, case_id: str = ""):
    """运行 maigret 用户名枚举

    Args:
        username: 要搜索的用户名
        case_id: 关联的案件 ID

    Returns:
        dict: {"username": str, "sites_found": list, "error": str|None}
    """
    import subprocess

    try:
        cmd = [
            'maigret', username,
            '--json', '--no-color',
            '--timeout', '10',
        ]
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        findings = parse_maigret_output(result.stdout)
        logger.info(
            f"maigret {username}: 找到 {len(findings)} 个站点"
        )
        return {
            "username": username,
            "sites_found": findings,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        logger.warning(f"maigret {username}: 超时")
        return {
            "username": username,
            "sites_found": [],
            "error": "timeout",
        }
    except FileNotFoundError:
        logger.warning("maigret 未安装")
        return {
            "username": username,
            "sites_found": [],
            "error": "maigret not installed",
        }
    except Exception as e:
        logger.error(f"maigret {username}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def parse_maigret_output(stdout):
    """解析 maigret JSON 输出"""
    findings = []
    if not stdout:
        return findings
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        # 尝试解析多行 JSON（每行一个 JSON 对象）
        for line in stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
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
                if isinstance(val, dict) and val.get("status") in (
                    "found",
                    "claimed",
                ):
                    findings.append({
                        "site": key,
                        "url": val.get("url", ""),
                        "status": val.get("status"),
                    })
    return findings
