#!/bin/bash
# 模型文件上传脚本（在本地 Windows Git Bash 中执行）
# 将本地模型文件上传到远程服务器
#
# 使用方法（在 Git Bash 或 WSL 中执行）:
#   bash server/upload_models.sh           # 上传 qwen3.6 主模型
#   bash server/upload_models.sh --ui-tars # 上传 UI-TARS 模型
#   bash server/upload_models.sh --all     # 上传所有模型
#
# 注意: 模型文件较大（qwen3.6 ~18.7GB, UI-TARS ~5.9GB），上传可能需要较长时间

set -e

# ============================================
# 配置
# ============================================
SERVER="root@XXX.XX.XX.XX"
REMOTE_DIR="/root/models"
LOCAL_MODEL_DIR="/c/Users/zibo/Desktop/pet_ai/模型"

# qwen3.6 模型文件
QWEN_MAIN="$LOCAL_MODEL_DIR/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
QWEN_MMPROJ="$LOCAL_MODEL_DIR/qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"

# UI-TARS 模型文件
UITARS_MAIN="$LOCAL_MODEL_DIR/UI-TARS/UI-TARS-1.5-7B.Q5_K_S.gguf"
UITARS_MMPROJ="$LOCAL_MODEL_DIR/UI-TARS/UI-TARS-1.5-7B.mmproj-Q8_0.gguf"

# ============================================
# 辅助函数
# ============================================

check_file() {
  local file="$1"
  local label="$2"
  if [ -f "$file" ]; then
    local size=$(du -h "$file" | cut -f1)
    echo "[OK] $label: $file ($size)"
    return 0
  else
    echo "[缺失] $label: $file"
    return 1
  fi
}

upload_file() {
  local local_file="$1"
  local remote_path="$2"
  local label="$3"

  if [ ! -f "$local_file" ]; then
    echo "[跳过] 文件不存在: $local_file"
    return 1
  fi

  local size=$(du -h "$local_file" | cut -f1)
  echo ""
  echo "------------------------------------------"
  echo "上传: $label"
  echo "  本地: $local_file ($size)"
  echo "  远程: $SERVER:$remote_path"
  echo "------------------------------------------"

  # 创建远程目录
  local remote_dir=$(dirname "$remote_path")
  ssh "$SERVER" "mkdir -p $remote_dir"

  # 上传文件（显示进度）
  scp -v "$local_file" "$SERVER:$remote_path"

  echo "[OK] $label 上传完成"
}

# ============================================
# 测试 SSH 连接
# ============================================
echo "=========================================="
echo "  模型文件上传脚本"
echo "=========================================="
echo ""
echo "测试 SSH 连接: $SERVER"
if ssh -o ConnectTimeout=10 "$SERVER" "echo 'SSH 连接成功' && nvidia-smi --query-gpu=name,memory.total --format=csv,noheader" 2>/dev/null; then
  echo "[OK] SSH 连接正常"
else
  echo "[错误] 无法连接到服务器: $SERVER"
  echo "  请检查:"
  echo "  1. 服务器是否在线"
  echo "  2. SSH 密钥是否已配置（ssh-keygen + ssh-copy-id）"
  echo "  3. 网络是否可达（ping XXX.XX.XX.XX）"
  exit 1
fi

# ============================================
# 检查本地文件
# ============================================
echo ""
echo "检查本地模型文件..."

if [ "${1:---qwen}" = "--all" ] || [ "${1:---qwen}" = "--qwen" ] || [ "${1:-}" = "" ]; then
  echo ""
  echo "--- qwen3.6 模型 ---"
  check_file "$QWEN_MAIN" "主模型" || true
  check_file "$QWEN_MMPROJ" "mmproj" || true
fi

if [ "${1:-}" = "--all" ] || [ "${1:-}" = "--ui-tars" ]; then
  echo ""
  echo "--- UI-TARS 模型 ---"
  check_file "$UITARS_MAIN" "主模型" || true
  check_file "$UITARS_MMPROJ" "mmproj" || true
fi

# ============================================
# 上传
# ============================================
case "${1:---qwen}" in
  --qwen|"")
    echo ""
    echo "开始上传 qwen3.6 模型..."
    upload_file "$QWEN_MAIN" "$REMOTE_DIR/qwen3.6/$(basename "$QWEN_MAIN")" "qwen3.6 主模型"
    upload_file "$QWEN_MMPROJ" "$REMOTE_DIR/qwen3.6/$(basename "$QWEN_MMPROJ")" "qwen3.6 mmproj"
    ;;
  --ui-tars)
    echo ""
    echo "开始上传 UI-TARS 模型..."
    upload_file "$UITARS_MAIN" "$REMOTE_DIR/UI-TARS/$(basename "$UITARS_MAIN")" "UI-TARS 主模型"
    upload_file "$UITARS_MMPROJ" "$REMOTE_DIR/UI-TARS/$(basename "$UITARS_MMPROJ")" "UI-TARS mmproj"
    ;;
  --all)
    echo ""
    echo "开始上传所有模型..."
    upload_file "$QWEN_MAIN" "$REMOTE_DIR/qwen3.6/$(basename "$QWEN_MAIN")" "qwen3.6 主模型"
    upload_file "$QWEN_MMPROJ" "$REMOTE_DIR/qwen3.6/$(basename "$QWEN_MMPROJ")" "qwen3.6 mmproj"
    upload_file "$UITARS_MAIN" "$REMOTE_DIR/UI-TARS/$(basename "$UITARS_MAIN")" "UI-TARS 主模型"
    upload_file "$UITARS_MMPROJ" "$REMOTE_DIR/UI-TARS/$(basename "$UITARS_MMPROJ")" "UI-TARS mmproj"
    ;;
  --help|-h)
    echo "用法: bash server/upload_models.sh [选项]"
    echo ""
    echo "选项:"
    echo "  (无参数)      仅上传 qwen3.6 模型（主模型 + mmproj）"
    echo "  --ui-tars     仅上传 UI-TARS 模型"
    echo "  --all         上传所有模型"
    echo "  --help, -h    显示帮助"
    exit 0
    ;;
  *)
    echo "未知选项: $1"
    exit 1
    ;;
esac

# ============================================
# 验证上传
# ============================================
echo ""
echo "=========================================="
echo "  上传完成，验证远程文件"
echo "=========================================="
ssh "$SERVER" "ls -lh $REMOTE_DIR/qwen3.6/ 2>/dev/null; echo '---'; ls -lh $REMOTE_DIR/UI-TARS/ 2>/dev/null"

echo ""
echo "下一步: 在服务器上安装 vLLM 并启动服务"
echo "  scp server/install_vllm.sh $SERVER:/root/"
echo "  scp server/serve_qwen.sh $SERVER:/root/"
echo "  ssh $SERVER"
echo "  bash install_vllm.sh"
echo "  bash serve_qwen.sh --daemon"
