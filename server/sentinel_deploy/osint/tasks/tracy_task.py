"""Tracy Task — email/phone 联邦 orchestrator

Tracy 是 email/phone 联邦 orchestrator，聚合多源查询。
封装为 Celery Task，支持异步执行和重试。
如果 tracy 未安装返回空结果。
"""
import json
import logging
import shutil

from celery_app import app

logger = logging.getLogger(__name__)


@app.task(bind=True, name='tasks.tracy_task.run')
def run_tracy(self, query: str, query_type: str = "email", case_id: str = ""):
    """运行 tracy 联邦查询

    Args:
        query: 查询值（email 或 phone）
        query_type: 查询类型 ("email" 或 "phone")
        case_id: 关联的案件 ID

    Returns:
        dict: {"query": str, "query_type": str, "findings": list, "error": str|None}
    """
    import subprocess

    # 检查 tracy 是否安装
    if not shutil.which('tracy'):
        logger.warning("tracy 未安装，返回空结果")
        return {
            "query": query,
            "query_type": query_type,
            "findings": [],
            "error": "tracy not installed",
        }

    try:
        if query_type == "email":
            cmd = ['tracy', '--email', query, '--json']
        elif query_type == "phone":
            cmd = ['tracy', '--phone', query, '--json']
        else:
            return {
                "query": query,
                "query_type": query_type,
                "findings": [],
                "error": f"unsupported query_type: {query_type}",
            }

        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300
        )
        findings = parse_tracy_output(result.stdout)
        logger.info(
            f"tracy {query_type}={query}: 找到 {len(findings)} 条记录"
        )
        return {
            "query": query,
            "query_type": query_type,
            "findings": findings,
            "error": None,
        }
    except subprocess.TimeoutExpired:
        logger.warning(f"tracy {query_type}={query}: 超时")
        return {
            "query": query,
            "query_type": query_type,
            "findings": [],
            "error": "timeout",
        }
    except FileNotFoundError:
        logger.warning("tracy 未安装")
        return {
            "query": query,
            "query_type": query_type,
            "findings": [],
            "error": "tracy not installed",
        }
    except Exception as e:
        logger.error(f"tracy {query_type}={query}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def parse_tracy_output(stdout):
    """解析 tracy JSON 输出

    tracy 输出 JSON 格式的结果，包含多个源的聚合信息。
    """
    findings = []
    if not stdout:
        return findings

    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        # 尝试逐行解析
        for line in stdout.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    findings.append(obj)
            except json.JSONDecodeError:
                continue
        return findings

    if isinstance(data, dict):
        # 结果可能在 results/findings/items 字段中
        items = (
            data.get("results")
            or data.get("findings")
            or data.get("items")
            or []
        )
        if isinstance(items, list):
            findings = items
        else:
            # 整个 dict 作为一个结果
            findings = [data]
    elif isinstance(data, list):
        findings = data

    return findings
