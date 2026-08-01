#!/bin/bash
set -e
BACKEND_DIR=/root/pet_ai_backend
PID_FILE=$BACKEND_DIR/backend.pid
LOG_FILE=$BACKEND_DIR/logs/backend.log
mkdir -p "$BACKEND_DIR/logs"

if [ -f "$PID_FILE" ]; then
  PID=$(cat "$PID_FILE")
  if kill -0 "$PID" 2>/dev/null; then
    echo "停止旧后端 PID: $PID"
    kill "$PID"
    for i in $(seq 1 30); do
      if ! kill -0 "$PID" 2>/dev/null; then break; fi
      sleep 1
    done
    kill -9 "$PID" 2>/dev/null || true
  fi
  rm -f "$PID_FILE"
fi

cd "$BACKEND_DIR"
# 验证 openai 已安装
/root/pet_ai_backend/venv/bin/python -c "import openai; print('openai', openai.__version__)"

nohup /root/pet_ai_backend/venv/bin/python main.py > "$LOG_FILE" 2>&1 &
PID=$!
echo "$PID" > "$PID_FILE"
echo "新后端 PID: $PID"
sleep 3
if kill -0 "$PID" 2>/dev/null; then
  echo "后端运行中"
  curl -s --max-time 5 http://localhost:9000/health || true
else
  echo "后端启动失败，日志："
  tail -30 "$LOG_FILE"
  exit 1
fi
