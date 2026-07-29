#!/bin/bash
# 重启后端服务
pkill -f 'python main.py' 2>/dev/null
sleep 3
cd /root/pet_ai_backend
nohup /root/pet_ai_backend/venv/bin/python main.py > logs/backend.log 2>&1 < /dev/null &
disown
sleep 6
curl -s --max-time 5 http://localhost:9000/health
echo
echo "DONE"
