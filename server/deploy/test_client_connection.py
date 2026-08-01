"""SSH 部署后客户端连接验证脚本

从本地测试远程服务器 XXX.XX.XX.XX:9000 的各个端点是否可用。
"""
import json
import sys
import urllib.request
import urllib.error

BASE = "http://XXX.XX.XX.XX:9000"
HEADERS = {"X-API-Key": "password", "Content-Type": "application/json"}
TIMEOUT = 10


def test(name: str, path: str, method: str = "GET", body: dict = None, timeout: int = TIMEOUT) -> None:
    url = f"{BASE}{path}"
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, headers=HEADERS, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            code = resp.status
            text = resp.read().decode("utf-8", errors="replace")
            snippet = text[:300].replace("\n", " ")
            print(f"  [{code}] {name}: {snippet}")
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")[:200]
        print(f"  [HTTP {e.code}] {name}: {body_text}")
    except Exception as e:
        print(f"  [ERR] {name}: {type(e).__name__}: {e}")


def main():
    print(f"=== 客户端连接测试 → {BASE} ===\n")

    print("--- 健康检查 ---")
    test("GET /health", "/health")
    test("GET /admin/status", "/admin/status")
    test("GET /search/health", "/search/health")
    test("GET /memory/health", "/memory/health")
    test("GET /sentinel/health", "/sentinel/health")

    print("\n--- LLM 模型 ---")
    test("GET /v1/models", "/v1/models")

    print("\n--- 对话 API（流式关闭，max_tokens=60，120s 超时）---")
    test("POST /v1/chat/completions", "/v1/chat/completions", "POST", {
        "model": "qwen3.6",
        "messages": [{"role": "user", "content": "用一句话介绍你自己"}],
        "max_tokens": 60,
        "stream": False,
    }, timeout=120)

    print("\n--- 网络搜索 API（30s 超时）---")
    test("GET /search/?q=electron+js", "/search/?q=electron+js&num_results=3", timeout=30)

    print("\n--- 记忆 API ---")
    test("GET /memory/list", "/memory/list?limit=3")

    print("\n--- 安全状态 ---")
    test("GET /safety/status", "/safety/status")

    print("\n=== 测试完成 ===")


if __name__ == "__main__":
    main()
