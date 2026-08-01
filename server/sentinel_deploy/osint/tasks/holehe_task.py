"""Holehe Task — 邮箱注册平台查询

查询邮箱在哪些平台注册。
封装为 Celery Task，支持异步执行和重试。
"""
import logging

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name='tasks.holehe_task.run')
def run_holehe(self, email: str, case_id: str = ""):
    """运行 holehe 邮箱注册平台查询

    Args:
        email: 要查询的邮箱地址
        case_id: 关联的案件 ID

    Returns:
        dict: {"email": str, "platforms": list, "error": str|None}
    """
    import subprocess

    try:
        cmd = ['holehe', email]
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        platforms = parse_holehe_output(result.stdout)
        logger.info(
            f"holehe {email}: 找到 {len(platforms)} 个注册平台"
        )
        return {
            "email": email,
            "platforms": platforms,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        logger.warning(f"holehe {email}: 超时")
        return {
            "email": email,
            "platforms": [],
            "error": "timeout",
        }
    except FileNotFoundError:
        logger.warning("holehe 未安装")
        return {
            "email": email,
            "platforms": [],
            "error": "holehe not installed",
        }
    except Exception as e:
        logger.error(f"holehe {email}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def parse_holehe_output(stdout):
    """解析 holehe 的 stdout，提取注册平台

    holehe 输出格式：
        [+] email@example.com is registered on:
         - Platform1
         - Platform2
        [-] email@example.com is not registered on:
         - Platform3
    """
    findings = []
    if not stdout:
        return findings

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
