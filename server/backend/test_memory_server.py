"""测试服务器端记忆系统 API"""
import json
import urllib.request

BASE = "http://localhost:9000"
API_KEY = "password"


def call(method: str, path: str, payload: dict = None) -> dict:
    url = f"{BASE}{path}"
    data = json.dumps(payload, ensure_ascii=False).encode() if payload else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {API_KEY}"})
    resp = urllib.request.urlopen(req, timeout=30)
    return json.loads(resp.read())


def test_stats():
    print("=== 测试 /memory/stats ===")
    r = call("GET", "/memory/stats")
    print(json.dumps(r, ensure_ascii=False, indent=2))


def test_add():
    print("\n=== 测试 /memory/add ===")
    r = call("POST", "/memory/add", {
        "content": "主人的办公电脑配置是 RTX 4080 SUPER",
        "type": "semantic",
        "entities": ["主人", "RTX 4080 SUPER"],
        "importance": 0.8,
    })
    print(json.dumps(r, ensure_ascii=False, indent=2))


def test_search():
    print("\n=== 测试 /memory/search ===")
    r = call("POST", "/memory/search", {"query": "主人用什么显卡？", "top_k": 5})
    print(json.dumps(r, ensure_ascii=False, indent=2))


def test_sync():
    print("\n=== 测试 /memory/sync ===")
    r = call("POST", "/memory/sync", {
        "memories": [
            {"content": "主人喜欢晚上写代码", "type": "semantic", "entities": ["主人"], "importance": 0.6},
            {"content": "主人养了一只虚拟宠物 Crowl", "type": "semantic", "entities": ["主人", "宠物 Crowl"], "importance": 0.9},
        ]
    })
    print(json.dumps(r, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    test_stats()
    test_add()
    test_search()
    test_sync()
    test_stats()
