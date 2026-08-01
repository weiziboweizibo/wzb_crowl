"""Sherlock Task — 用户名搜索

在数百个社交网站上搜索用户名。
封装为 Celery Task，支持异步执行和重试。
"""
import json
import logging

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name='tasks.sherlock_task.run')
def run_sherlock(self, username: str, case_id: str = ""):
    """运行 sherlock 用户名搜索

    Args:
        username: 要搜索的用户名
        case_id: 关联的案件 ID

    Returns:
        dict: {"username": str, "sites_found": list, "error": str|None}
    """
    import subprocess

    try:
        cmd = [
            'sherlock', username,
            '--json', '--timeout', '10',
            '--print-found',
        ]
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        findings = parse_sherlock_output(result.stdout)
        logger.info(
            f"sherlock {username}: 找到 {len(findings)} 个站点"
        )
        return {
            "username": username,
            "sites_found": findings,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        logger.warning(f"sherlock {username}: 超时")
        return {
            "username": username,
            "sites_found": [],
            "error": "timeout",
        }
    except FileNotFoundError:
        logger.warning("sherlock 未安装")
        return {
            "username": username,
            "sites_found": [],
            "error": "sherlock not installed",
        }
    except Exception as e:
        logger.error(f"sherlock {username}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def parse_sherlock_output(stdout):
    """解析 sherlock JSON 输出

    sherlock 输出每行一个 JSON 对象。
    """
    findings = []
    if not stdout:
        return findings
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
