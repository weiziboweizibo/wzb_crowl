#!/usr/bin/env python3
"""Debug: print HF name mapping for ssm_conv1d tensor."""
import sys
sys.path.insert(0, "/root/anaconda3/envs/vllm/lib/python3.11/site-packages")

from vllm_gguf_plugin.weights_adapter.default import GGUFWeightsAdapter
from vllm.config import ModelConfig
from vllm.transformers_utils.config import get_config

# Load the HF config
hf_config = get_config(
    model="Qwen/Qwen3.6-35B-A3B",
    trust_remote_code=True,
    revision=None,
    download_dir=None,
)

# Create model config
model_config = ModelConfig(
    model="Qwen/Qwen3.6-35B-A3B",
    tokenizer="Qwen/Qwen3.6-35B-A3B",
    trust_remote_code=True,
    dtype="bfloat16",
    seed=0,
    hf_config=hf_config,
)

# Create adapter
adapter = GGUFWeightsAdapter(model_config.hf_config)

# Patch hf_config like the adapter does
model_path = "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
model_config.hf_config = adapter.patch_hf_config(model_path, model_config.hf_config)

# Build name map
gguf_to_hf_name_map = adapter.build_name_map(model_config)

# Print all conv1d-related mappings
print("=== conv1d / ssm_conv1d mappings ===")
for gguf_name, hf_name in sorted(gguf_to_hf_name_map.items()):
    if "conv1d" in gguf_name.lower() or "conv1d" in hf_name.lower():
        print(f"  {gguf_name} -> {hf_name}")

# Print all ssm-related mappings for layer 0
print("\n=== All ssm mappings for layer 0 ===")
for gguf_name, hf_name in sorted(gguf_to_hf_name_map.items()):
    if gguf_name.startswith("blk.0.ssm") or gguf_name.startswith("blk.0.attn"):
        print(f"  {gguf_name} -> {hf_name}")

# Check what the model parameter name is
print("\n=== Checking model parameter names ===")
from vllm.model_executor.models.registry import ModelRegistry
import torch

# Get the model class
model_cls = ModelRegistry.resolve_model_cls(model_config.hf_config)
print(f"Model class: {model_cls}")

# Check if it's a text-only class
print(f"Model class name: {model_cls.__name__}")
