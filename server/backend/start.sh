#!/bin/bash
# 启动统一后端服务（LM Studio + FastAPI 网关）
# 使用方法:
#   bash start.sh              # 前台启动
#   bash start.sh --daemon     # 后台启动
#   bash start.sh --stop       # 停止
#   bash start.sh --status     # 查看状态

BACKEND_DIR="/root/pet_ai_backend"
PID_FILE="/root/pet_ai_backend/backend.pid"
LOG_FILE="/root/pet_ai_backend/logs/backend.log"

mkdir -p "$BACKEND_DIR/logs" "$BACKEND_DIR/data"

case "${1:---foreground}" in
  --daemon|-d)
    if [ -f "$PID_FILE" ]; then
      PID=$(cat "$PID_FILE")
      if kill -0 "$PID" 2>/dev/null; then
        echo "后端已在运行 (PID: $PID)"
        exit 1
      fi
    fi
    # 确保 LM Studio daemon 已启动
    lms daemon up 2>/dev/null || true
    cd "$BACKEND_DIR"
    # 优先使用虚拟环境 Python，避免系统 Python 缺少依赖
    if [ -f "$BACKEND_DIR/venv/bin/python" ]; then
        PYTHON="$BACKEND_DIR/venv/bin/python"
    else
        PYTHON="python3"
    fi
    nohup "$PYTHON" main.py > "$LOG_FILE" 2>&1 &
    PID=$!
    echo "$PID" > "$PID_FILE"
    echo "后端已后台启动 (PID: $PID)"
    echo "日志: tail -f $LOG_FILE"
    sleep 3
    if kill -0 "$PID" 2>/dev/null; then
      echo "进程运行中"
    else
      echo "进程已退出，请检查日志"
      cat "$LOG_FILE" | tail -20
      rm -f "$PID_FILE"
      exit 1
    fi
    ;;
  --stop|-s)
    if [ -f "$PID_FILE" ]; then
      PID=$(cat "$PID_FILE")
      kill "$PID" 2>/dev/null
      sleep 2
      kill -9 "$PID" 2>/dev/null
      rm -f "$PID_FILE"
      echo "后端已停止"
    else
      echo "后端未运行"
    fi
    # 停止 LM Studio 服务器和已加载的模型
    lms server stop 2>/dev/null || true
    lms unload --all 2>/dev/null || true
    ;;
  --status)
    if [ -f "$PID_FILE" ]; then
      PID=$(cat "$PID_FILE")
      if kill -0 "$PID" 2>/dev/null; then
        echo "后端运行中 (PID: $PID)"
      else
        echo "后端已退出 (PID 文件残留)"
        rm -f "$PID_FILE"
      fi
    else
      echo "后端未运行"
    fi
    echo "---LM Studio---"
    lms daemon status 2>/dev/null && echo "" || echo "daemon 未运行"
    echo "---API---"
    curl -s --max-time 3 http://localhost:9000/health 2>/dev/null && echo "" || echo "API 不可达"
    ;;
  --foreground|-f|"")
    # 确保 LM Studio daemon 已启动
    lms daemon up 2>/dev/null || true
    cd "$BACKEND_DIR"
    # 优先使用虚拟环境 Python，避免系统 Python 缺少依赖
    if [ -f "$BACKEND_DIR/venv/bin/python" ]; then
        exec "$BACKEND_DIR/venv/bin/python" main.py
    else
        exec python3 main.py
    fi
    ;;
  *)
    echo "用法: bash start.sh [--daemon|--stop|--status|--foreground]"
    exit 1
    ;;
esac
