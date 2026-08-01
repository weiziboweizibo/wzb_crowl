#!/usr/bin/env python3
"""Verify syntax of osint_tools.py and ai_agent_searcher.py on the server."""
import ast
import sys

files = ["osint_tools.py", "ai_agent_searcher.py"]
all_ok = True
for f in files:
    try:
        with open(f, encoding="utf-8") as fp:
            ast.parse(fp.read())
        print(f"{f} OK")
    except SyntaxError as e:
        print(f"{f} FAIL: line {e.lineno}: {e.msg}")
        all_ok = False

sys.exit(0 if all_ok else 1)
