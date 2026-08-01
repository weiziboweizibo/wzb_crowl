#!/usr/bin/env python3
"""
Debug script to find params with shape [2048, 1, 4] and GGUF tensors with shape [2048, 4].
"""
import sys
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

import torch
import gguf
from transformers import AutoConfig, AutoModelForCausalLM

MODEL_PATH = "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
HF_CONFIG_PATH = "Qwen/Qwen3.6-35B-A3B"

def main():
    print("Loading HF config...")
    config = AutoConfig.from_pretrained(HF_CONFIG_PATH, trust_remote_code=True)
    text_config = config.get_text_config()

    print("Creating dummy model...")
    with torch.device("meta"):
        dummy_model = AutoModelForCausalLM.from_config(
            text_config, trust_remote_code=True
        )

    state_dict = dummy_model.state_dict()

    # Check ALL 3D model parameters
    print("=== ALL 3D model parameters ===")
    for name, param in state_dict.items():
        if len(param.shape) == 3:
            print(f"  {name}: {tuple(param.shape)}")

    # Check model parameters with shape containing 2048 and 4
    print("\n=== Params with shape [2048, 1, 4] ===")
    for name, param in state_dict.items():
        if tuple(param.shape) == (2048, 1, 4):
            print(f"  {name}: {tuple(param.shape)}")

    # Check model parameters with last dim = 4
    print("\n=== Params with last dim = 4 ===")
    for name, param in state_dict.items():
        if param.shape[-1] == 4:
            print(f"  {name}: {tuple(param.shape)}")

    # Open GGUF file
    print("\n=== Reading GGUF file ===")
    reader = gguf.GGUFReader(MODEL_PATH)

    # Check GGUF tensors with shape [2048, 4]
    print("\n=== GGUF tensors with shape [2048, 4] ===")
    for tensor in reader.tensors:
        shape = tuple(int(s) for s in tensor.shape)
        if shape == (2048, 4):
            print(f"  {tensor.name}: {shape} (type={tensor.tensor_type})")

    # Check GGUF tensors with shape [4, 2048]
    print("\n=== GGUF tensors with shape [4, 2048] ===")
    for tensor in reader.tensors:
        shape = tuple(int(s) for s in tensor.shape)
        if shape == (4, 2048):
            print(f"  {tensor.name}: {shape} (type={tensor.tensor_type})")

    # Check first few GGUF tensor names for layer 0
    print("\n=== GGUF tensors for blk.0 (first 40) ===")
    count = 0
    for tensor in reader.tensors:
        if tensor.name.startswith("blk.0."):
            shape = tuple(int(s) for s in tensor.shape)
            print(f"  {tensor.name}: {shape} (type={tensor.tensor_type})")
            count += 1
            if count >= 40:
                break

    return 0


if __name__ == "__main__":
    sys.exit(main())
