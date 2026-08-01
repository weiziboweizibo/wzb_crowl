#!/usr/bin/env python3
"""
Debug script to find which weight causes the size mismatch [2048] vs [1, 2048].

Checks which model parameters have shape [1, 2048] and which GGUF tensors have shape [2048].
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
    # Load HF config
    print("Loading HF config...")
    config = AutoConfig.from_pretrained(HF_CONFIG_PATH, trust_remote_code=True)
    print(f"model_type: {config.model_type}")

    text_config = config.get_text_config()
    print(f"text_config.num_hidden_layers: {text_config.num_hidden_layers}")

    # Create dummy model (text-only, using text_config)
    print("Creating dummy model...")
    with torch.device("meta"):
        dummy_model = AutoModelForCausalLM.from_config(
            text_config, trust_remote_code=True
        )

    state_dict = dummy_model.state_dict()
    print(f"Total state_dict entries: {len(state_dict)}")

    # Check model parameters with shape [1, 2048]
    print("\n=== Params with shape [1, 2048] ===")
    for name, param in state_dict.items():
        if tuple(param.shape) == (1, 2048):
            print(f"  {name}: {tuple(param.shape)}")

    # Check model parameters with first dim = 1
    print("\n=== Params with first dim = 1 and total elements = 2048 ===")
    for name, param in state_dict.items():
        if param.shape[0] == 1 and param.numel() == 2048:
            print(f"  {name}: {tuple(param.shape)}")

    # Open GGUF file
    print("\n=== Reading GGUF file ===")
    reader = gguf.GGUFReader(MODEL_PATH)

    # Check GGUF tensors with shape [2048]
    print("\n=== GGUF tensors with shape [2048] ===")
    count = 0
    for tensor in reader.tensors:
        if tuple(tensor.shape) == (2048,):
            print(f"  {tensor.name}: {tuple(tensor.shape)} (type={tensor.tensor_type})")
            count += 1
            if count >= 30:
                break

    # Check GGUF tensors with shape [1, 2048]
    print("\n=== GGUF tensors with shape [1, 2048] ===")
    count = 0
    for tensor in reader.tensors:
        if tuple(tensor.shape) == (1, 2048):
            print(f"  {tensor.name}: {tuple(tensor.shape)} (type={tensor.tensor_type})")
            count += 1
            if count >= 30:
                break

    return 0


if __name__ == "__main__":
    sys.exit(main())
