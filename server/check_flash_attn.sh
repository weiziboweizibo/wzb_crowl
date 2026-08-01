#!/bin/bash
echo "=== daemon pid ==="
pgrep -f 'llmster' | head -3
echo "=== daemon env (flash/llama) ==="
dpid=$(pgrep -f 'llmster' | head -1)
if [ -n "$dpid" ]; then
    cat /proc/$dpid/environ 2>/dev/null | tr '\0' '\n' | grep -iE 'flash|attention|LLAMA' | head -10
fi
echo "=== llama-server cmdline ==="
lpid=$(pgrep -f 'llama-server' | head -1)
if [ -n "$lpid" ]; then
    cat /proc/$lpid/cmdline 2>/dev/null | tr '\0' ' '
    echo
    echo "--- env (flash/llama) ---"
    cat /proc/$lpid/environ 2>/dev/null | tr '\0' '\n' | grep -iE 'flash|attention|LLAMA' | head -10
fi
echo "=== memory log ==="
grep -iE 'memory|chromadb|embedding|记忆' /root/pet_ai_backend/data/logs/pet_ai.log | tail -10
echo "=== memory stats ==="
curl -s --max-time 5 http://localhost:9000/memory/stats 2>/dev/null
echo
echo "=== embedding model dir ==="
ls -la /root/pet_ai_backend/data/embedding_model/ 2>/dev/null | head -5
