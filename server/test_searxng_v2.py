"""测试 SearXNG 分页（使用不同的查询避免引擎限速）

用法（本地执行）:
    python server/test_searxng_v2.py
"""
import sys
import subprocess

HOST = "XXX.XX.XX.XX"
USER = "root"
SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=15"]


REMOTE_SCRIPT = r'''
import json, urllib.request, urllib.parse, time

# 使用不同的查询，避免触发同一个引擎的限速
queries = [
    ("Python asyncio tutorial", "google,wikipedia,bing"),
    ("machine learning introduction", "google,wikipedia,bing"),
]

for query, engines in queries:
    print(f"\n=== Query: {query} (engines: {engines}) ===")
    all_urls = set()
    all_results = []

    for page_no in range(1, 6):
        params = {
            "q": query,
            "format": "json",
            "engines": engines,
            "pageno": str(page_no),
            "language": "en",
        }
        url = f"http://localhost:8888/search?{urllib.parse.urlencode(params)}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Pet-AI-Server/2.0"})
            resp = urllib.request.urlopen(req, timeout=30)
            data = json.loads(resp.read().decode("utf-8"))
            results = data.get("results", [])
            new_urls = []
            for r in results:
                u = r.get("url", "")
                if u and u not in all_urls:
                    all_urls.add(u)
                    new_urls.append(u)
            all_results.extend(results)
            print(f"  Page {page_no}: {len(results)} results, {len(new_urls)} new, total unique={len(all_urls)}")
            if not results:
                print(f"    -> 空结果，停止翻页")
                break
            time.sleep(1)
        except Exception as e:
            print(f"  Page {page_no}: ERROR: {type(e).__name__}: {e}")
            break

    print(f"  汇总: {len(all_results)} raw, {len(all_urls)} unique URLs")
    # 显示 unresponsive_engines
    if data and data.get("unresponsive_engines"):
        print(f"  Unresponsive engines: {data['unresponsive_engines']}")
'''


def main():
    print("=" * 60)
    print("SearXNG 分页测试 v2（不同查询避免限速）")
    print("=" * 60)

    result = subprocess.run(
        ["ssh"] + SSH_OPTS + [f"{USER}@{HOST}", "python3 -"],
        input=REMOTE_SCRIPT.encode("utf-8"),
        capture_output=True,
        timeout=180,
    )

    print(result.stdout.decode("utf-8", errors="replace"))
    if result.returncode != 0:
        print(f"\n[STDERR]\n{result.stderr.decode('utf-8', errors='replace')}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
