"""测试 SearXNG 分页是否返回不同结果（在服务器上运行）

用法（本地执行）:
    python server/test_searxng_pagination.py
"""
import sys
import subprocess

HOST = "XXX.XX.XX.XX"
USER = "root"
SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=15"]


# 服务器端运行的 Python 脚本
REMOTE_SCRIPT = r'''
import json, urllib.request, urllib.parse, time

query = "RTX 5090"
engines = "bing,duckduckgo,google,baidu"
all_urls = set()
all_results = []

for page_no in range(1, 8):
    params = {
        "q": query,
        "format": "json",
        "engines": engines,
        "pageno": str(page_no),
        "language": "zh-CN",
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
        print(f"Page {page_no}: {len(results)} results, {len(new_urls)} new URLs, total unique={len(all_urls)}")
        if not results:
            print(f"  -> 空结果，停止翻页")
            break
        time.sleep(0.5)
    except Exception as e:
        print(f"Page {page_no}: ERROR: {type(e).__name__}: {e}")
        break

print(f"\n=== 汇总 ===")
print(f"总页数查询: {page_no}")
print(f"总原始结果数: {len(all_results)}")
print(f"去重后唯一 URL 数: {len(all_urls)}")
print(f"\n前 10 个唯一 URL:")
for i, u in enumerate(list(all_urls)[:10]):
    print(f"  {i+1}. {u}")
'''


def main():
    print("=" * 60)
    print("SearXNG 分页测试（验证 pageno 参数是否有效）")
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
