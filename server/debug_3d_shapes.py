#!/usr/bin/env python3
"""
Debug script to find 3D parameters and their GGUF counterparts.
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
    print(f"Total state_dict entries: {len(state_dict)}")

    # Check model parameters with 3D shape
    print("\n=== 3D model parameters ===")
    for name, param in state_dict.items():
        if len(param.shape) == 3:
            print(f"  {name}: {tuple(param.shape)}")

    # Open GGUF file
    print("\n=== Reading GGUF file ===")
    reader = gguf.GGUFReader(MODEL_PATH)

    # Check GGUF tensors with 2D shape [2048, 4] or similar
    print("\n=== GGUF tensors with shape containing 4 as last dim ===")
    count = 0
    for tensor in reader.tensors:
        shape = tuple(int(s) for s in tensor.shape)
        if len(shape) >= 2 and shape[-1] == 4:
            print(f"  {tensor.name}: {shape} (type={tensor.tensor_type})")
            count += 1
            if count >= 30:
                break

    # Check all GGUF tensor shapes
    print("\n=== All unique GGUF tensor shapes ===")
    shapes = set()
    for tensor in reader.tensors:
        shape = tuple(int(s) for s in tensor.shape)
        shapes.add(shape)
    for shape in sorted(shapes):
        # count how many tensors have this shape
        cnt = sum(1 for t in reader.tensors if tuple(int(s) for s in t.shape) == shape)
        print(f"  {shape}: {cnt} tensors")

    return 0


if __name__ == "__main__":
    sys.exit(main())
