#!/usr/bin/env python3
"""Debug: print HF name mapping for ssm_conv1d tensor using gguf-py directly."""
import sys
sys.path.insert(0, "/root/anaconda3/envs/vllm/lib/python3.11/site-packages")

import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from gguf import GGUFReader
from transformers import AutoConfig

# Load HF config
hf_config = AutoConfig.from_pretrained("Qwen/Qwen3.6-35B-A3B", trust_remote_code=True)
print(f"Config type: {type(hf_config).__name__}")
print(f"model_type: {hf_config.model_type}")

# Get text_config for qwen3_5_moe
text_config = getattr(hf_config, "text_config", hf_config)
num_layers = getattr(text_config, "num_hidden_layers", getattr(hf_config, "num_hidden_layers", None))
print(f"num_hidden_layers: {num_layers}")

# Try to build the name map using gguf-py
# The gguf-py library has tensor name map functionality
try:
    from gguf.tensor_mapping import TensorNameMap, BLOCK_TENSOR_NAMES
    print("\n=== BLOCK_TENSOR_NAMES keys ===")
    for key in sorted(BLOCK_TENSOR_NAMES.keys()):
        print(f"  {key}")
except ImportError as e:
    print(f"Import error: {e}")

# Try another approach: read GGUF tensors and use the gguf lib's name mapping
gguf_path = "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
reader = GGUFReader(gguf_path)

# Get all tensor names for blk.0
print("\n=== GGUF tensors for blk.0 ===")
for tensor in reader.tensors:
    if tensor.name.startswith("blk.0.ssm") or tensor.name.startswith("blk.0.attn"):
        print(f"  {tensor.name}: shape={tensor.shape}, type={tensor.tensor_type}")

# Now try to use gguf's name mapping to find the HF name for ssm_conv1d
print("\n=== Trying gguf tensor name mapping ===")
try:
    from gguf.constants import GGUFEndian, GGUFValueType, GGUFTensorType
    # The gguf library has a mapping from GGUF names to HF names
    # Let's check if there's a mapping for ssm_conv1d
    import gguf.quants as quants

    # Try to use the vllm-gguf-plugin's mapping
    from vllm_gguf_plugin.weights_adapter.default import GGUFWeightsAdapter

    adapter = GGUFWeightsAdapter(hf_config)

    # Patch the config first
    adapter_config = adapter.patch_hf_config(gguf_path, hf_config)

    # Build name map - we need to create a mock model_config
    # Let's try building directly
    from vllm_gguf_plugin.weights_adapter.default import GGUFWeightsAdapter

    # The build_name_map needs a model_config with specific attributes
    # Let's check what build_name_map needs
    import inspect
    sig = inspect.signature(adapter.build_name_map)
    print(f"build_name_map signature: {sig}")

    # Try calling it with the gguf metadata
    # First, let's see what build_name_map does
    source = inspect.getsource(adapter.build_name_map)
    print(f"\nbuild_name_map source (first 2000 chars):")
    print(source[:2000])

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
