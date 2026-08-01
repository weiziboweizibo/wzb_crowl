#!/bin/bash
# 直接测试 vLLM GGUF 加载（不通过后端）
# 用于验证 vllm-gguf-plugin 是否工作

source /root/anaconda3/etc/profile.d/conda.sh
conda activate vllm

export HF_ENDPOINT=https://hf-mirror.com
export CUDA_VISIBLE_DEVICES=0

echo "=== 启动 vLLM serve 测试 GGUF ==="
echo "模型: qwen3.6"
echo "时间: $(date)"
echo ""

# 启动 vLLM（前台运行，便于观察日志）
vllm serve /root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf \
  --served-model-name qwen3.6 \
  --api-key password \
  --host 0.0.0.0 \
  --port 9001 \
  --max-model-len 32768 \
  --gpu-memory-utilization 0.95 \
  --max-num-seqs 64 \
  --trust-remote-code \
  --load-format gguf \
  --tokenizer Qwen/Qwen3.6-35B-A3B \
  --hf-config-path Qwen/Qwen3.6-35B-A3B \
  --language-model-only \
  --cpu-offload-gb 6 \
  2>&1 | tee /tmp/vllm_test_direct.log
