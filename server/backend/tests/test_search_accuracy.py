"""搜索准确度验证脚本（在服务器上运行）

测试内容：
1. SearXNG 直接查询（验证引擎配置和 JSON API）
2. web_search API 端点测试
3. deep_search API 端点测试

运行：
    python3 /root/pet_ai_backend/tests/test_search_accuracy.py
"""
import json
import sys
import time
import urllib.request
import urllib.parse

API_BASE = "http://localhost:9000"
API_KEY = "password"
SEARXNG_URL = "http://localhost:8888"


def test_searxng_direct():
    """测试 1: SearXNG 直接查询（验证引擎配置和 JSON API）"""
    print("\n" + "=" * 60)
    print("[测试 1] SearXNG 直接查询")
    print("=" * 60)

    queries = [
        ("RTX 5090 MSRP price official", "en"),
        ("RTX 5090 官方售价", "zh-CN"),
        ("best open source vector database 2026", "en"),
    ]

    for query, lang in queries:
        print(f"\n--- 查询: '{query}' (language={lang}) ---")
        params = {
            "q": query,
            "format": "json",
            "categories": "general",
            "language": lang,
            "pageno": "1",
            "safesearch": "1",
            "engines": "bing,baidu,duckduckgo,wikipedia,brave",
        }
        post_data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(
            f"{SEARXNG_URL}/search",
            data=post_data,
            headers={
                "User-Agent": "Pet-AI-Test/1.0",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            method="POST",
        )
        try:
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            elapsed = time.time() - t0

            results = data.get("results", [])
            print(f"  返回 {len(results)} 条结果，耗时 {elapsed:.2f}s")
            print(f"  无响应引擎: {data.get('unresponsive_engines', [])}")
            for i, r in enumerate(results[:5]):
                title = r.get("title", "")[:70]
                url = r.get("url", "")[:80]
                score = r.get("score", 0)
                engines = r.get("engines", [])
                print(f"  [{i+1}] score={score:.2f} engines={engines}")
                print(f"       title: {title}")
                print(f"       url:   {url}")
        except Exception as e:
            print(f"  失败: {type(e).__name__}: {e}")


def test_web_search_api():
    """测试 2: web_search API 端点"""
    print("\n" + "=" * 60)
    print("[测试 2] web_search API 端点")
    print("=" * 60)

    # 通过 /chat/action 调用 web_search 工具
    # 这里直接测试 SearXNG 客户端的行为（模拟 web_search 调用）
    sys.path.insert(0, "/root/pet_ai_backend")
    try:
        from search.searxng_client import get_searxng_client

        client = get_searxng_client()

        test_cases = [
            {
                "query": "RTX 5090 MSRP price official",
                "language": "en",
                "max_results": 5,
                "desc": "英文精确查询（应返回 NVIDIA 官方或权威媒体报道的价格）",
            },
            {
                "query": "请问RTX 5090的官方建议售价是多少？",
                "language": "zh-CN",
                "max_results": 5,
                "desc": "中文自然语言查询（测试查询预处理：去除'请问'和'？'）",
            },
            {
                "query": "Python asyncio concurrent tasks",
                "language": "en",
                "max_results": 5,
                "desc": "技术文档查询（应返回官方文档或高质量技术文章）",
            },
        ]

        for tc in test_cases:
            print(f"\n--- {tc['desc']} ---")
            print(f"    query: '{tc['query']}'")
            print(f"    language: {tc['language']}, max_results: {tc['max_results']}")

            t0 = time.time()
            result = client.search(
                query=tc["query"],
                language=tc["language"],
                max_results=tc["max_results"],
            )
            elapsed = time.time() - t0

            if "error" in result:
                print(f"    失败: {result['error']}")
                continue

            print(f"    返回 {result.get('result_count', 0)} 条，耗时 {elapsed:.2f}s")
            print(f"    垃圾过滤: {result.get('spam_filtered', 0)} 条")
            print(f"    无响应引擎: {result.get('unresponsive_engines', [])}")

            for i, r in enumerate(result.get("results", [])[:5]):
                print(f"    [{i+1}] score={r.get('score', 0)} engines={r.get('engines', [])}")
                print(f"         title: {r.get('title', '')[:70]}")
                print(f"         url:   {r.get('url', '')[:80]}")
                snippet = r.get("snippet", "")[:120]
                print(f"         snippet: {snippet}")

    except Exception as e:
        print(f"  导入或执行失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


def test_deep_search_api():
    """测试 3: deep_search API 端点"""
    print("\n" + "=" * 60)
    print("[测试 3] deep_search API 端点")
    print("=" * 60)

    # 通过 /search/deep 端点调用深度搜索
    payload = {
        "query": "NVIDIA RTX 5090的官方建议售价是多少",
        "language": "zh-CN",
        "max_rounds": 3,
        "results_per_search": 8,
    }

    print(f"\n--- 深度搜索: '{payload['query']}' ---")
    print(f"    max_rounds={payload['max_rounds']}, results_per_search={payload['results_per_search']}")

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{API_BASE}/search/deep",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": API_KEY,
        },
        method="POST",
    )

    try:
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        elapsed = time.time() - t0

        print(f"    耗时: {elapsed:.1f}s")
        print(f"    轮次: {data.get('rounds_used', 0)}")
        print(f"    URL 数: {data.get('total_urls', 0)}")
        print(f"    搜索词: {data.get('search_queries', [])}")
        print(f"    置信度: {data.get('confidence', 'N/A')}")
        print(f"    摘要: {data.get('summary', '')}")

        report = data.get("report", "")
        print(f"\n    报告 ({len(report)} 字):")
        print("    " + "-" * 50)
        for line in report.split("\n"):
            print(f"    {line}")
        print("    " + "-" * 50)

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"    HTTP 错误 {e.code}: {body[:500]}")
    except Exception as e:
        print(f"    失败: {type(e).__name__}: {e}")


def main():
    print("=" * 60)
    print("搜索准确度验证")
    print("=" * 60)

    # 测试 1: SearXNG 直接查询
    test_searxng_direct()

    # 测试 2: web_search API
    test_web_search_api()

    # 测试 3: deep_search API（耗时较长）
    print("\n[提示] deep_search 测试可能需要 1-3 分钟，请耐心等待...")
    test_deep_search_api()

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)


if __name__ == "__main__":
    main()
