"""测试 SearXNG 是否能返回最多 64 条结果（在服务器上运行）

用法（本地执行）:
    python server/test_searxng_64.py
"""
import sys
import subprocess
import json
from pathlib import Path

HOST = "XXX.XX.XX.XX"
USER = "root"
SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=15"]


# 服务器端运行的 Python 脚本（避免 PowerShell 引号转义问题）
REMOTE_SCRIPT = r'''
import json, urllib.request

queries = [
    ("RTX 5090", "bing,duckduckgo,google,baidu"),
    ("RTX 5090 specifications price", "bing,duckduckgo,google"),
    ("RTX 5090 规格 价格", "bing,baidu,google"),
]

for q, engines in queries:
    url = f"http://localhost:8888/search?q={urllib.parse.quote(q)}&format=json&engines={engines}&max_results=64"
    try:
        req = urllib.request.Request(url)
        resp = urllib.request.urlopen(req, timeout=30)
        data = json.loads(resp.read().decode("utf-8"))
        results = data.get("results", [])
        print(f"Query: {q}")
        print(f"  Engines: {engines}")
        print(f"  Results count: {len(results)}")
        # 统计独立域名
        hosts = set()
        for r in results:
            h = r.get("host", "") or r.get("url", "")
            if h:
                hosts.add(h.split("/")[0] if "/" in h else h)
        print(f"  Unique hosts: {len(hosts)}")
        # 显示前 5 条
        for i, r in enumerate(results[:5]):
            title = (r.get("title") or "?")[:70]
            url_r = (r.get("url") or "")[:80]
            print(f"    {i+1}. {title}")
            print(f"       {url_r}")
        # 显示最后一条
        if len(results) > 5:
            r = results[-1]
            title = (r.get("title") or "?")[:70]
            print(f"    ... {len(results)}. {title}")
        print()
    except Exception as e:
        print(f"Query: {q} -> ERROR: {type(e).__name__}: {e}")
        print()
'''


def main():
    # 通过 SSH 在服务器上运行 Python 脚本
    cmd = ["ssh"] + SSH_OPTS + [f"{USER}@{HOST}", "python3 -c '" + REMOTE_SCRIPT.replace("'", "'\\''") + "'"]
    # 上面的方法在 PowerShell 中引号会有问题，改用 stdin 管道

    print("=" * 60)
    print("SearXNG 64 条结果测试（在服务器上运行）")
    print("=" * 60)

    # 使用 stdin 管道把脚本传给远程 python3
    result = subprocess.run(
        ["ssh"] + SSH_OPTS + [f"{USER}@{HOST}", "python3 -"],
        input=REMOTE_SCRIPT.encode("utf-8"),
        capture_output=True,
        timeout=120,
    )

    print(result.stdout.decode("utf-8", errors="replace"))
    if result.returncode != 0:
        print(f"\n[STDERR]\n{result.stderr.decode('utf-8', errors='replace')}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
