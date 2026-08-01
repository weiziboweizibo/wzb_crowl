#!/usr/bin/env python3
"""
Debug script to find which weight causes the size mismatch [2048] vs [1, 2048].

This script loads the GGUF weights using the GGUF plugin adapter and checks
which weights have shape mismatches with the model parameters.
"""
import sys
sys.path.insert(0, "/root/anaconda3/envs/vllm/lib/python3.11/site-packages")

import torch
import gguf
from transformers import AutoModelForCausalLM, AutoConfig
from vllm_gguf_plugin.weights_adapter.default import GGUFWeightsAdapter
from vllm_gguf_plugin.weight_utils import get_gguf_weight_type_map

MODEL_PATH = "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
HF_CONFIG_PATH = "Qwen/Qwen3.6-35B-A3B"

def main():
    import os
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

    # Load HF config
    print("Loading HF config...")
    config = AutoConfig.from_pretrained(HF_CONFIG_PATH, trust_remote_code=True)
    print(f"model_type: {config.model_type}")

    # Get text_config for nested configs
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

    # Create model config mock
    class MockModelConfig:
        def __init__(self):
            self.hf_config = config
            self.trust_remote_code = True

    model_config = MockModelConfig()

    # Patch hf_config
    adapter = GGUFWeightsAdapter()
    print("Patching HF config...")
    adapter.patch_hf_config(MODEL_PATH, config)

    print("Building name map...")
    gguf_to_hf_name_map = adapter.build_name_map(model_config)
    print(f"Name map entries: {len(gguf_to_hf_name_map)}")

    # Get weight type map
    print("Getting weight type map...")
    weight_type_map = adapter.get_weight_type_map(MODEL_PATH, gguf_to_hf_name_map)

    # Check for shape mismatches
    print("\n=== Checking for shape mismatches ===")

    # Open GGUF file to get tensor shapes
    reader = gguf.GGUFReader(MODEL_PATH)

    # Build a map of GGUF tensor names to shapes
    gguf_shapes = {}
    for tensor in reader.tensors:
        gguf_shapes[tensor.name] = tuple(tensor.shape)

    # Check each HF parameter
    mismatches = []
    for hf_name, param in state_dict.items():
        # Find the GGUF name for this HF name
        gguf_name = None
        for gname, hname in gguf_to_hf_name_map.items():
            if hname == hf_name:
                gguf_name = gname
                break

        if gguf_name is None:
            # Check if it's a qweight or qweight_type
            if hf_name.endswith(".weight"):
                base = hf_name[:-7]
                # Try as qweight
                gguf_name_qw = None
                for gname, hname in gguf_to_hf_name_map.items():
                    if hname == base + ".qweight" or hname == hf_name:
                        gguf_name_qw = gname
                        break
                if gguf_name_qw:
                    gguf_name = gguf_name_qw
            continue  # Skip for now

        if gguf_name and gguf_name in gguf_shapes:
            gguf_shape = gguf_shapes[gguf_name]
            param_shape = tuple(param.shape)
            if gguf_shape != param_shape:
                mismatches.append({
                    "hf_name": hf_name,
                    "gguf_name": gguf_name,
                    "gguf_shape": gguf_shape,
                    "param_shape": param_shape,
                })

    print(f"\nFound {len(mismatches)} shape mismatches:")
    for m in mismatches[:30]:
        print(f"  HF: {m['hf_name']}")
        print(f"    GGUF: {m['gguf_name']}")
        print(f"    GGUF shape: {m['gguf_shape']}")
        print(f"    Param shape: {m['param_shape']}")
        print()

    if len(mismatches) > 30:
        print(f"  ... and {len(mismatches) - 30} more")

    # Also check which params with shape [1, 2048] exist
    print("\n=== Params with shape containing 1 as first dim ===")
    for hf_name, param in state_dict.items():
        if param.shape[0] == 1 and len(param.shape) > 1:
            print(f"  {hf_name}: {tuple(param.shape)}")

    # Check which GGUF tensors have shape [2048]
    print("\n=== GGUF tensors with shape [2048] ===")
    count = 0
    for gname, gshape in gguf_shapes.items():
        if gshape == (2048,):
            # Find corresponding HF name
            hf_name = gguf_to_hf_name_map.get(gname, "???")
            print(f"  GGUF: {gname} -> HF: {hf_name}")
            count += 1
            if count >= 20:
                break

    return 0


if __name__ == "__main__":
    sys.exit(main())
