"""SpiderFoot Task — SpiderFoot API 扫描

通过 SpiderFoot REST API 启动扫描并轮询结果。
SpiderFoot 运行在 http://localhost:5001。
封装为 Celery Task，支持异步执行和重试。
"""
import logging
import time

from celery_app import app

logger = logging.getLogger(__name__)

# SpiderFoot API 配置
SPIDERFOOT_URL = "http://localhost:5001"
# API 密钥（默认 SpiderFoot 本地无需认证，但远程需要）
SPIDERFOOT_API_KEY = ""
# 轮询间隔（秒）
POLL_INTERVAL = 5
# 最大轮询时间（秒）
MAX_POLL_TIME = 540  # 9 分钟（软超时前完成）


@app.task(bind=True, name='tasks.spiderfoot_task.run')
def run_spiderfoot(self, target: str, scan_type: str = "all", case_id: str = ""):
    """运行 SpiderFoot 扫描

    通过 HTTP API 启动扫描，轮询等待完成，返回结果。

    Args:
        target: 扫描目标（域名/IP/邮箱/用户名等）
        scan_type: 扫描类型模块（默认 "all"）
        case_id: 关联的案件 ID

    Returns:
        dict: {"target": str, "scan_id": str, "findings": list, "error": str|None}
    """
    import httpx

    try:
        # Step 1: 启动扫描
        scan_id = _start_scan(target, scan_type)
        if not scan_id:
            return {
                "target": target,
                "scan_id": "",
                "findings": [],
                "error": "failed to start scan",
            }
        logger.info(f"SpiderFoot 扫描已启动: {target} -> {scan_id}")

        # Step 2: 轮询等待完成
        elapsed = 0
        while elapsed < MAX_POLL_TIME:
            time.sleep(POLL_INTERVAL)
            elapsed += POLL_INTERVAL
            status = _get_scan_status(scan_id)
            if status == "FINISHED":
                break
            elif status == "ERROR-FAILED":
                return {
                    "target": target,
                    "scan_id": scan_id,
                    "findings": [],
                    "error": "scan failed",
                }
            logger.debug(
                f"SpiderFoot {scan_id}: status={status}, "
                f"elapsed={elapsed}s"
            )
        else:
            logger.warning(
                f"SpiderFoot {scan_id}: 轮询超时 {MAX_POLL_TIME}s"
            )

        # Step 3: 获取结果
        findings = _get_scan_results(scan_id)
        logger.info(
            f"SpiderFoot {target}: 找到 {len(findings)} 条结果"
        )
        return {
            "target": target,
            "scan_id": scan_id,
            "findings": findings,
            "error": None,
        }
    except Exception as e:
        logger.error(f"SpiderFoot {target}: 异常 {e}")
        raise self.retry(exc=e, countdown=30)


def _start_scan(target: str, scan_type: str = "all") -> str:
    """启动 SpiderFoot 扫描，返回 scan_id"""
    import httpx

    try:
        with httpx.Client(timeout=httpx.Timeout(30.0)) as client:
            resp = client.post(
                f"{SPIDERFOOT_URL}/api/scan",
                json={
                    "target": target,
                    "type": scan_type,
                },
            )
            if resp.status_code != 200:
                logger.warning(f"SpiderFoot start 返回 {resp.status_code}")
                return ""
            data = resp.json()
            # scan_id 可能在 scan_id 或 id 字段
            return data.get("scan_id") or data.get("id") or ""
    except Exception as e:
        logger.warning(f"SpiderFoot 启动扫描失败: {e}")
        return ""


def _get_scan_status(scan_id: str) -> str:
    """获取扫描状态"""
    import httpx

    try:
        with httpx.Client(timeout=httpx.Timeout(10.0)) as client:
            resp = client.get(
                f"{SPIDERFOOT_URL}/api/scan/{scan_id}"
            )
            if resp.status_code != 200:
                return "UNKNOWN"
            data = resp.json()
            return data.get("status", "UNKNOWN")
    except Exception as e:
        logger.warning(f"SpiderFoot 状态查询失败: {e}")
        return "UNKNOWN"


def _get_scan_results(scan_id: str) -> list:
    """获取扫描结果"""
    import httpx

    try:
        with httpx.Client(timeout=httpx.Timeout(30.0)) as client:
            resp = client.get(
                f"{SPIDERFOOT_URL}/api/scan/{scan_id}/results"
            )
            if resp.status_code != 200:
                logger.warning(f"SpiderFoot results 返回 {resp.status_code}")
                return []
            data = resp.json()
            # 结果可能在 results/items 字段
            results = (
                data.get("results")
                or data.get("items")
                or data
            )
            if isinstance(results, list):
                return results
            if isinstance(results, dict):
                return list(results.values())
            return []
    except Exception as e:
        logger.warning(f"SpiderFoot 结果获取失败: {e}")
        return []
