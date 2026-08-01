"""FlareSolverr 代理客户端

FlareSolverr: http://localhost:8191
功能：绕过 Cloudflare 挑战，获取受保护页面的 HTML
"""
import httpx


class FlareSolverrClient:
    """FlareSolverr 代理客户端

    通过 FlareSolverr 服务绕过 Cloudflare 的 JS 挑战，
    获取受保护页面的 HTML 内容、cookies 和状态码。
    服务不可用时返回空结果。
    """

    def __init__(self, base_url: str = "http://localhost:8191"):
        self.base_url = base_url.rstrip("/")

    async def get(self, url: str, max_timeout: int = 60000) -> dict:
        """通过 FlareSolverr 获取受 Cloudflare 保护的页面

        Args:
            url: 目标页面 URL
            max_timeout: FlareSolverr 最大超时（毫秒）

        Returns:
            {"html": str, "url": str, "status_code": int, "cookies": list}
            失败时包含 "error" 字段
        """
        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(120.0)
            ) as client:
                resp = await client.post(
                    f"{self.base_url}/v1",
                    json={
                        "cmd": "request.get",
                        "url": url,
                        "maxTimeout": max_timeout,
                    },
                )
                data = resp.json()
                if data.get("status") == "ok":
                    solution = data.get("solution", {})
                    return {
                        "html": solution.get("response", ""),
                        "url": solution.get("url", url),
                        "status_code": solution.get("status", 200),
                        "cookies": solution.get("cookies", []),
                    }
                return {
                    "html": "",
                    "url": url,
                    "status_code": 0,
                    "cookies": [],
                    "error": data.get("message", "unknown"),
                }
        except Exception as e:
            return {
                "html": "",
                "url": url,
                "status_code": 0,
                "cookies": [],
                "error": str(e),
            }
