#!/bin/bash
# vLLM 安装脚本（在服务器上执行）
# 服务器: root@XXX.XX.XX.XX (RTX 4080 SUPER 16GB)
# 用途: 为桌面宠物 AI 部署远程 LLM 服务，OpenAI 兼容 API
#
# 使用方法:
#   ssh root@XXX.XX.XX.XX
#   bash install_vllm.sh
#
# 或直接远程执行:
#   scp install_vllm.sh root@XXX.XX.XX.XX:/root/
#   ssh root@XXX.XX.XX.XX "bash /root/install_vllm.sh"

set -e

echo "=========================================="
echo "  vLLM 安装脚本（桌面宠物远程模型服务）"
echo "=========================================="

# 检查是否为 root
if [ "$EUID" -ne 0 ]; then
  echo "[警告] 建议 root 用户执行，当前用户: $(whoami)"
fi

# 检查 GPU
echo ""
echo "[1/5] 检查 NVIDIA GPU..."
if command -v nvidia-smi &> /dev/null; then
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
  GPU_MEM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
  echo "GPU 显存: ${GPU_MEM} MiB"
else
  echo "[错误] 未检测到 nvidia-smi，请确认已安装 NVIDIA 驱动"
  exit 1
fi

# 检查 CUDA
echo ""
echo "[2/5] 检查 CUDA..."
if command -v nvcc &> /dev/null; then
  nvcc --version | grep "release"
  CUDA_VERSION=$(nvcc --version | grep -oP 'release \K[\d.]+')
  echo "CUDA 版本: ${CUDA_VERSION}"
else
  echo "[警告] 未找到 nvcc，将尝试使用 conda 自带的 CUDA 运行时"
fi

# 创建模型目录
echo ""
echo "[3/5] 创建模型目录..."
mkdir -p /root/models/qwen3.6
mkdir -p /root/models/UI-TARS
echo "模型目录: /root/models/qwen3.6, /root/models/UI-TARS"

# 检查 Anaconda
echo ""
echo "[4/5] 检查 Anaconda / Python 环境..."
if [ -f "/root/anaconda3/bin/conda" ]; then
  echo "检测到 Anaconda: /root/anaconda3"
  CONDA_BASE="/root/anaconda3"
  source "$CONDA_BASE/etc/profile.d/conda.sh"
else
  echo "[警告] 未检测到 Anaconda，将使用系统 Python"
  CONDA_BASE=""
fi

# 创建 vLLM 专用 conda 环境
VLLM_ENV="vllm"
echo ""
echo "[5/5] 创建 vLLM conda 环境: ${VLLM_ENV}..."

if [ -n "$CONDA_BASE" ]; then
  # 检查环境是否已存在
  if conda env list | grep -q "^${VLLM_ENV} "; then
    echo "环境 ${VLLM_ENV} 已存在，跳过创建"
  else
    conda create -y -n "$VLLM_ENV" python=3.11
    echo "环境 ${VLLM_ENV} 创建完成 (Python 3.11)"
  fi

  conda activate "$VLLM_ENV"
  echo "当前 Python: $(python --version)"
  echo "当前 pip: $(pip --version)"
else
  echo "Python 版本: $(python3 --version 2>/dev/null || python --version)"
fi

# 安装 vLLM
echo ""
echo "=========================================="
echo "  安装 vLLM（这可能需要几分钟）"
echo "=========================================="

# 检查是否已安装
if pip show vllm &> /dev/null; then
  INSTALLED_VERSION=$(pip show vllm | grep Version | awk '{print $2}')
  echo "vLLM 已安装: v${INSTALLED_VERSION}"
  echo "如需升级: pip install --upgrade vllm"
else
  echo "正在安装 vLLM..."
  # vLLM 自带 CUDA 运行时，不需要单独安装 CUDA toolkit
  # 使用 PyPI 安装最新稳定版
  pip install vllm
  echo "vLLM 安装完成"
fi

# 验证安装
echo ""
echo "=========================================="
echo "  验证安装"
echo "=========================================="
python -c "import vllm; print(f'vLLM 版本: {vllm.__version__}')" 2>/dev/null || \
  python -c "import vllm; print('vLLM 导入成功')" || \
  echo "[警告] vLLM 导入失败，请检查依赖"

# 检查模型文件
echo ""
echo "=========================================="
echo "  检查模型文件"
echo "=========================================="
QWEN_MAIN="/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
QWEN_MMPROJ="/root/models/qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"

if [ -f "$QWEN_MAIN" ]; then
  SIZE=$(du -h "$QWEN_MAIN" | cut -f1)
  echo "[OK] 主模型: $QWEN_MAIN ($SIZE)"
else
  echo "[缺失] 主模型未找到: $QWEN_MAIN"
  echo "  请从本地上传模型文件:"
  echo "  scp -r /c/Users/zibo/Desktop/pet_ai/模型/qwen3.6/*.gguf root@XXX.XX.XX.XX:/root/models/qwen3.6/"
fi

if [ -f "$QWEN_MMPROJ" ]; then
  SIZE=$(du -h "$QWEN_MMPROJ" | cut -f1)
  echo "[OK] mmproj: $QWEN_MMPROJ ($SIZE)"
else
  echo "[缺失] mmproj 未找到: $QWEN_MMPROJ"
  echo "  请从本地上传:"
  echo "  scp /c/Users/zibo/Desktop/pet_ai/模型/qwen3.6/mmproj*.gguf root@XXX.XX.XX.XX:/root/models/qwen3.6/"
fi

echo ""
echo "=========================================="
echo "  安装完成！"
echo "=========================================="
echo ""
echo "下一步: 启动模型服务"
echo "  bash serve_qwen.sh"
echo ""
echo "或手动启动:"
echo "  conda activate vllm"
echo "  vllm serve /root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf \\"
echo "    --served-model-name qwen3.6 \\"
echo "    --api-key password \\"
echo "    --host 0.0.0.0 --port 8000 \\"
echo "    --max-model-len 32768 \\"
echo "    --gpu-memory-utilization 0.90 \\"
echo "    --mmproj-file /root/models/qwen3.6/mmproj-Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-f16.gguf"
