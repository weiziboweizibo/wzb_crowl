#!/bin/bash
# 重启后端服务
pkill -f 'python3 main.py' 2>/dev/null
sleep 2
cd /root/pet_ai_backend
nohup python3 main.py > logs/backend.log 2>&1 &
echo $! > backend.pid
echo "Backend started, PID=$(cat backend.pid)"
sleep 6
echo "=== HEALTH ==="
curl -s --max-time 5 http://localhost:9000/health
echo
echo "=== MCP HEALTH ==="
curl -s --max-time 5 http://localhost:8003/health
echo
echo "=== SENTINEL HEALTH ==="
curl -s --max-time 5 http://localhost:9000/sentinel/health
echo
