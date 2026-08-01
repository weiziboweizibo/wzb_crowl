#!/bin/bash
# vLLM 模型服务启动脚本（在服务器上执行）
# 部署 qwen3.6 模型，OpenAI 兼容 API
#
# 使用方法:
#   bash serve_qwen.sh              # 前台启动（可看到日志）
#   bash serve_qwen.sh --daemon     # 后台启动（nohup）
#   bash serve_qwen.sh --stop       # 停止后台服务
#   bash serve_qwen.sh --status     # 查看服务状态
#   bash serve_qwen.sh --restart    # 重启后台服务

# ============================================
# 配置（与桌面宠物 backend/config.py 保持一致）
# ============================================
MODEL_PATH="/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
MMPROJ_PATH="/root/models/qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"
SERVED_MODEL_NAME="qwen3.6"
API_KEY="password"
HOST="0.0.0.0"
PORT=8000
MAX_MODEL_LEN=32768          # 上下文窗口（与 config.context_window 一致）
GPU_MEM_UTIL=0.90            # GPU 显存利用率（RTX 4080 SUPER 16GB）
MAX_NUM_SEQS=64              # 最大并发序列数
TRUST_REMOTE_CODE="--trust-remote-code"

# conda 环境
CONDA_ENV="vllm"
CONDA_BASE="/root/anaconda3"

# 日志和 PID 文件
LOG_FILE="/root/vllm_qwen3.log"
PID_FILE="/root/vllm_qwen3.pid"

# ============================================
# 辅助函数
# ============================================

activate_env() {
  if [ -f "$CONDA_BASE/etc/profile.d/conda.sh" ]; then
    source "$CONDA_BASE/etc/profile.d/conda.sh"
    conda activate "$CONDA_ENV" 2>/dev/null || {
      echo "[错误] 无法激活 conda 环境: $CONDA_ENV"
      echo "  请先运行 install_vllm.sh 安装环境"
      exit 1
    }
  else
    echo "[警告] 未找到 Anaconda，使用系统 Python"
  fi
}

check_model() {
  if [ ! -f "$MODEL_PATH" ]; then
    echo "[错误] 模型文件不存在: $MODEL_PATH"
    echo ""
    echo "请从本地上传模型文件:"
    echo "  scp -r /c/Users/zibo/Desktop/pet_ai/模型/qwen3.6/*.gguf root@XXX.XX.XX.XX:/root/models/qwen3.6/"
    exit 1
  fi
  SIZE=$(du -h "$MODEL_PATH" | cut -f1)
  echo "[OK] 主模型: $MODEL_PATH ($SIZE)"

  if [ -f "$MMPROJ_PATH" ]; then
    SIZE=$(du -h "$MMPROJ_PATH" | cut -f1)
    echo "[OK] mmproj: $MMPROJ_PATH ($SIZE)"
    HAS_MMPROJ=true
  else
    echo "[警告] mmproj 未找到，将以纯文本模式启动（不支持图片输入）"
    echo "  mmproj 路径: $MMPROJ_PATH"
    HAS_MMPROJ=false
  fi
}

build_serve_cmd() {
  # 构建 vllm serve 命令参数
  SERVE_ARGS=(
    "$MODEL_PATH"
    "--served-model-name" "$SERVED_MODEL_NAME"
    "--api-key" "$API_KEY"
    "--host" "$HOST"
    "--port" "$PORT"
    "--max-model-len" "$MAX_MODEL_LEN"
    "--gpu-memory-utilization" "$GPU_MEM_UTIL"
    "--max-num-seqs" "$MAX_NUM_SEQS"
    $TRUST_REMOTE_CODE
  )

  if [ "$HAS_MMPROJ" = true ]; then
    SERVE_ARGS+=("--mmproj-file" "$MMPROJ_PATH")
  fi
}

start_foreground() {
  echo "=========================================="
  echo "  vLLM 模型服务（前台模式）"
  echo "=========================================="
  echo "模型: $SERVED_MODEL_NAME"
  echo "地址: http://$HOST:$PORT/v1"
  echo "API Key: $API_KEY"
  echo "上下文: $MAX_MODEL_LEN tokens"
  echo "GPU 利用率: $GPU_MEM_UTIL"
  echo "=========================================="
  echo ""
  check_model
  activate_env
  build_serve_cmd

  echo ""
  echo "启动命令:"
  echo "  vllm serve ${SERVE_ARGS[*]}"
  echo ""
  echo "按 Ctrl+C 停止"
  echo "------------------------------------------"

  exec vllm serve "${SERVE_ARGS[@]}"
}

start_daemon() {
  echo "=========================================="
  echo "  vLLM 模型服务（后台模式）"
  echo "=========================================="

  # 检查是否已在运行
  if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
      echo "[错误] 服务已在运行 (PID: $PID)"
      echo "  如需重启: bash serve_qwen.sh --restart"
      exit 1
    else
      echo "[警告] PID 文件存在但进程已死，清理中..."
      rm -f "$PID_FILE"
    fi
  fi

  check_model
  activate_env
  build_serve_cmd

  echo "模型: $SERVED_MODEL_NAME"
  echo "地址: http://$HOST:$PORT/v1"
  echo "API Key: $API_KEY"
  echo "上下文: $MAX_MODEL_LEN tokens"
  echo "日志: $LOG_FILE"
  echo ""

  nohup vllm serve "${SERVE_ARGS[@]}" > "$LOG_FILE" 2>&1 &
  PID=$!
  echo "$PID" > "$PID_FILE"
  echo "[OK] vLLM 后台启动 (PID: $PID)"
  echo "  日志: tail -f $LOG_FILE"
  echo "  停止: bash serve_qwen.sh --stop"
  echo "  状态: bash serve_qwen.sh --status"

  # 等待几秒检查是否启动成功
  sleep 3
  if kill -0 "$PID" 2>/dev/null; then
    echo ""
    echo "[OK] 进程运行中，等待模型加载（通常需要 30-60 秒）..."
    echo "  可通过以下命令检查是否就绪:"
    echo "  curl http://localhost:$PORT/v1/models -H 'Authorization: Bearer $API_KEY'"
  else
    echo ""
    echo "[错误] 进程已退出，请检查日志:"
    echo "  tail -50 $LOG_FILE"
    rm -f "$PID_FILE"
    exit 1
  fi
}

stop_service() {
  echo "停止 vLLM 服务..."
  if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
      kill "$PID"
      echo "[OK] 已发送 SIGTERM (PID: $PID)"
      # 等待进程退出
      for i in $(seq 1 10); do
        if ! kill -0 "$PID" 2>/dev/null; then
          echo "[OK] 进程已退出"
          rm -f "$PID_FILE"
          exit 0
        fi
        sleep 1
      done
      # 强制杀
      echo "[警告] 进程未退出，发送 SIGKILL..."
      kill -9 "$PID" 2>/dev/null
      rm -f "$PID_FILE"
      echo "[OK] 进程已强制终止"
    else
      echo "[警告] 进程不存在 (PID: $PID)"
      rm -f "$PID_FILE"
    fi
  else
    echo "[警告] PID 文件不存在，尝试通过端口查找..."
    # 通过端口查找进程
    PID=$(lsof -ti :$PORT 2>/dev/null || true)
    if [ -n "$PID" ]; then
      kill "$PID"
      echo "[OK] 已停止端口 $PORT 上的进程 (PID: $PID)"
    else
      echo "[警告] 未找到占用端口 $PORT 的进程"
    fi
  fi
}

show_status() {
  echo "=========================================="
  echo "  vLLM 服务状态"
  echo "=========================================="

  # 检查进程
  if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if kill -0 "$PID" 2>/dev/null; then
      echo "进程状态: 运行中 (PID: $PID)"
      # 检查 CPU/内存
      ps -p "$PID" -o pid,%cpu,%mem,etime,cmd --no-headers 2>/dev/null || true
    else
      echo "进程状态: 已退出 (PID 文件残留)"
      rm -f "$PID_FILE"
    fi
  else
    echo "进程状态: 未启动（无 PID 文件）"
  fi

  # 检查端口
  echo ""
  if command -v lsof &> /dev/null; then
    PORT_PID=$(lsof -ti :$PORT 2>/dev/null || true)
    if [ -n "$PORT_PID" ]; then
      echo "端口 $PORT: 已占用 (PID: $PORT_PID)"
    else
      echo "端口 $PORT: 未占用"
    fi
  fi

  # 检查 API 可用性
  echo ""
  echo "API 健康检查..."
  HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" \
    --max-time 5 \
    -H "Authorization: Bearer $API_KEY" \
    "http://localhost:$PORT/v1/models" 2>/dev/null || echo "000")

  if [ "$HTTP_CODE" = "200" ]; then
    echo "API 状态: [OK] 可用 (HTTP 200)"
    echo ""
    echo "可用模型:"
    curl -s --max-time 5 \
      -H "Authorization: Bearer $API_KEY" \
      "http://localhost:$PORT/v1/models" 2>/dev/null | \
      python3 -m json.tool 2>/dev/null || \
    curl -s --max-time 5 \
      -H "Authorization: Bearer $API_KEY" \
      "http://localhost:$PORT/v1/models"
  elif [ "$HTTP_CODE" = "000" ]; then
    echo "API 状态: [不可达] 服务可能未启动或仍在加载"
  else
    echo "API 状态: [异常] HTTP $HTTP_CODE"
  fi

  # GPU 状态
  echo ""
  if command -v nvidia-smi &> /dev/null; then
    echo "GPU 状态:"
    nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv,noheader
  fi

  # 日志尾部
  echo ""
  if [ -f "$LOG_FILE" ]; then
    echo "最近日志（最后 5 行）:"
    tail -5 "$LOG_FILE"
  fi
}

# ============================================
# 主入口
# ============================================

case "${1:---foreground}" in
  --daemon|-d)
    start_daemon
    ;;
  --stop|-s)
    stop_service
    ;;
  --status)
    show_status
    ;;
  --restart|-r)
    stop_service
    sleep 2
    start_daemon
    ;;
  --foreground|-f|"")
    start_foreground
    ;;
  --help|-h)
    echo "用法: bash serve_qwen.sh [选项]"
    echo ""
    echo "选项:"
    echo "  (无参数)      前台启动（可看日志，Ctrl+C 停止）"
    echo "  --daemon, -d  后台启动（nohup，日志写入 $LOG_FILE）"
    echo "  --stop, -s    停止后台服务"
    echo "  --status      查看服务状态（进程/端口/API/GPU/日志）"
    echo "  --restart, -r 重启后台服务"
    echo "  --help, -h    显示帮助"
    echo ""
    echo "配置:"
    echo "  模型: $SERVED_MODEL_NAME ($MODEL_PATH)"
    echo "  地址: http://$HOST:$PORT/v1"
    echo "  API Key: $API_KEY"
    echo "  上下文: $MAX_MODEL_LEN tokens"
    ;;
  *)
    echo "未知选项: $1"
    echo "使用 --help 查看帮助"
    exit 1
    ;;
esac
