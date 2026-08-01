"""Harvester Task — 域名信息收集

使用 theHarvester 收集域名关联的邮箱、子域名、IP。
封装为 Celery Task，支持异步执行和重试。
"""
import logging

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name='tasks.harvester_task.run')
def run_harvester(self, domain: str, case_id: str = ""):
    """运行 theHarvester 域名信息收集

    Args:
        domain: 要收集信息的域名
        case_id: 关联的案件 ID

    Returns:
        dict: {"domain": str, "findings": list, "error": str|None}
    """
    import subprocess

    try:
        cmd = ['theHarvester', '-d', domain, '-b', 'all']
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        findings = parse_harvester_output(result.stdout)
        logger.info(
            f"theHarvester {domain}: 找到 {len(findings)} 条记录"
        )
        return {
            "domain": domain,
            "findings": findings,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        logger.warning(f"theHarvester {domain}: 超时")
        return {
            "domain": domain,
            "findings": [],
            "error": "timeout",
        }
    except FileNotFoundError:
        logger.warning("theHarvester 未安装")
        return {
            "domain": domain,
            "findings": [],
            "error": "theHarvester not installed",
        }
    except Exception as e:
        logger.error(f"theHarvester {domain}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def parse_harvester_output(stdout):
    """解析 theHarvester 输出，提取 emails/hosts/ips

    theHarvester 输出格式：
        [*] Emails found:
        user@example.com
        [*] Hosts found:
        www.example.com
        [*] IPs found:
        1.2.3.4
    """
    findings = []
    if not stdout:
        return findings

    current_section = None
    for line in stdout.split("\n"):
        line = line.strip()
        if not line:
            continue
        lower = line.lower()

        # 检测章节标题
        if "emails" in lower and ":" in lower:
            current_section = "email"
            continue
        elif ("hosts" in lower or "subdomains" in lower) and ":" in lower:
            current_section = "host"
            continue
        elif "ips" in lower and ":" in lower:
            current_section = "ip"
            continue
        elif "vhosts" in lower and ":" in lower:
            current_section = "vhost"
            continue

        # 跳过空章节
        if current_section is None:
            continue

        # 跳过标题行（以 [*] 开头）
        if line.startswith("[*]") or line.startswith("[!]"):
            continue

        # 数据行
        value = line.split(":")[-1].strip() if ":" in line else line
        if value and not value.endswith(":"):
            # 简单验证
            if current_section == "email" and "@" in value:
                findings.append({"type": "email", "value": value})
            elif current_section == "host" and "." in value:
                findings.append({"type": "host", "value": value})
            elif current_section == "ip":
                findings.append({"type": "ip", "value": value})
            elif current_section == "vhost":
                findings.append({"type": "vhost", "value": value})

    return findings
