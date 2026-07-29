#!/bin/bash
latest=$(ls -t /root/.lmstudio/server-logs/2026-07/ 2>/dev/null | head -1)
echo "=== Looking for qwythos load triggers ==="
grep -n "qwythos\|load_model\|unloading\|terminated" /root/.lmstudio/server-logs/2026-07/$latest 2>/dev/null | tail -40
