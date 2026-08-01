#!/bin/bash
# SENTINEL-OSINT 原生服务一键启动脚本
#
# 启动 4 个原生 Python 服务，替代 Docker 容器（部分镜像不存在或需 GPU）：
#   1. dump_hub_mock.py   端口 8001  泄露库查询（Elasticsearch）
#   2. leaky_mock.py      端口 8002  Leaky 泄露查询（MongoDB）
#   3. clip_service.py    端口 8101  CLIP 图文嵌入
#   4. compreface_mock.py 端口 3300  CompreFace 人脸识别
#
# 使用 nohup + setsid 脱离 SSH 会话，每个服务独立日志，PID 记录到 /tmp/sentinel_native_pids。
# 脚本相对路径自动定位服务目录，也支持 SERVICES_DIR 环境变量覆盖。
set -euo pipefail

# ============================================
# 路径定位（避免硬编码绝对路径）
# ============================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 默认服务目录：脚本相对路径 ../../backend/sentinel/services
# 服务器部署后端在 /root/pet_ai_backend/ 时，可通过环境变量覆盖：
#   SERVICES_DIR=/root/pet_ai_backend/sentinel/services ./start_native_services.sh
SERVICES_DIR="${SERVICES_DIR:-$SCRIPT_DIR/../../backend/sentinel/services}"

# 日志目录
LOG_DIR="${LOG_DIR:-/tmp/sentinel_native_logs}"
mkdir -p "$LOG_DIR"

# PID 记录文件
PID_FILE="/tmp/sentinel_native_pids"

# Python 解释器（优先 python3）
PYTHON_BIN="${PYTHON_BIN:-python3}"

# ============================================
# 服务定义
# ============================================
# 每项: "服务名|脚本文件|端口"
SERVICES=(
  "dump_hub|dump_hub_mock.py|8001"
  "leaky|leaky_mock.py|8002"
  "clip|clip_service.py|8101"
  "compreface|compreface_mock.py|3300"
)

# ============================================
# 前置检查
# ============================================
if [ ! -d "$SERVICES_DIR" ]; then
  echo "[error] 服务目录不存在: $SERVICES_DIR"
  echo "        请通过 SERVICES_DIR 环境变量指定正确路径"
  exit 1
fi

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "[error] 未找到 $PYTHON_BIN，请先安装 Python 3"
  exit 1
fi

# 检查 FastAPI/uvicorn 是否可用
if ! "$PYTHON_BIN" -c "import fastapi, uvicorn, httpx" 2>/dev/null; then
  echo "[warn] 缺少 fastapi/uvicorn/httpx，正在安装..."
  pip3 install fastapi 'uvicorn[standard]' httpx pydantic || {
    echo "[error] 依赖安装失败，请手动执行: pip3 install fastapi 'uvicorn[standard]' httpx pydantic"
    exit 1
  }
fi

# ============================================
# 清空旧 PID 文件
# ============================================
: > "$PID_FILE"
echo "========================================"
echo " SENTINEL 原生服务启动"
echo " 服务目录: $SERVICES_DIR"
echo " 日志目录: $LOG_DIR"
echo " PID 文件: $PID_FILE"
echo "========================================"

# ============================================
# 逐个启动服务
# ============================================
start_service() {
  local name="$1"
  local script="$2"
  local port="$3"
  local script_path="$SERVICES_DIR/$script"
  local log_file="$LOG_DIR/${name}.log"

  if [ ! -f "$script_path" ]; then
    echo "[error] 脚本不存在: $script_path，跳过 $name"
    return 1
  fi

  echo "[start] $name (端口 $port) ..."

  # 使用 nohup + setsid 脱离 SSH 会话，独立日志文件
  setsid nohup "$PYTHON_BIN" "$script_path" \
    > "$log_file" 2>&1 < /dev/null &

  local pid=$!
  echo "$name=$pid" >> "$PID_FILE"
  echo "  PID: $pid"
  echo "  日志: $log_file"

  # 等待端口就绪（最多 15 次 × 1s）
  local i=0
  while [ $i -lt 15 ]; do
    if curl -s "http://localhost:${port}/health" >/dev/null 2>&1; then
      echo "  [ok] $name 已就绪"
      return 0
    fi
    sleep 1
    i=$((i + 1))
  done
  echo "  [warn] $name 健康检查未通过（可能仍在启动，详见日志）"
  return 0
}

for entry in "${SERVICES[@]}"; do
  IFS='|' read -r name script port <<< "$entry"
  start_service "$name" "$script" "$port"
done

# ============================================
# 输出汇总
# ============================================
echo ""
echo "========================================"
echo " 启动完成 - PID 清单"
echo "========================================"
cat "$PID_FILE"
echo ""
echo "查看日志: tail -f $LOG_DIR/<服务名>.log"
echo "停止服务: kill \$(awk -F= '{print \$2}' $PID_FILE)"
echo "========================================"
