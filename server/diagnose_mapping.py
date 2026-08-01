#!/usr/bin/env python3
"""Diagnose the GGUF plugin's weight mapping for Qwen3.5 MoE."""
import sys
sys.path.insert(0, '/root/anaconda3/envs/vllm/lib/python3.11/site-packages')

import gguf
import torch
from transformers import AutoConfig, AutoModelForCausalLM

# Load the Qwen3.5 MoE config
print("=== Loading HF config ===")
config = AutoConfig.from_pretrained(
    "Qwen/Qwen3.6-35B-A3B",
    trust_remote_code=True,
)
print(f"model_type: {config.model_type}")
print(f"architectures: {config.architectures}")

text_config = config.get_text_config()
print(f"text_config type: {type(text_config).__name__}")
print(f"text_config.num_hidden_layers: {text_config.num_hidden_layers}")

# Get the GGUF arch
model_type = config.model_type.replace("_", "")  # qwen35moe
print(f"\nGGUF model_type: {model_type}")

arch = None
for key, value in gguf.MODEL_ARCH_NAMES.items():
    if value == model_type:
        arch = key
        break
print(f"GGUF arch: {arch}")

# Get the gguf tensor name map
text_name_map = gguf.get_tensor_name_map(arch, text_config.num_hidden_layers)

# List all GGUF tensors in the file
print("\n=== GGUF file tensors (layer 0 and 3 only) ===")
reader = gguf.GGUFReader("/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf")
gguf_tensor_names = set()
for tensor in reader.tensors:
    name = tensor.name
    gguf_tensor_names.add(name)
    if name.startswith("blk.0.") or name.startswith("blk.3."):
        print(f"  {name}: shape={tensor.shape}, type={tensor.tensor_type}")

# Check what the gguf library maps for linear_attn params
print("\n=== Checking gguf library tensor name map for linear_attn ===")
linear_attn_params = [
    "model.layers.0.linear_attn.dt_bias",
    "model.layers.0.linear_attn.A_log",
    "model.layers.0.linear_attn.conv1d.weight",
    "model.layers.0.linear_attn.norm.weight",
    "model.layers.0.linear_attn.out_proj.weight",
    "model.layers.0.linear_attn.in_proj_qkv.weight",
    "model.layers.0.linear_attn.in_proj_z.weight",
    "model.layers.0.linear_attn.in_proj_b.weight",
    "model.layers.0.linear_attn.in_proj_a.weight",
]
for hf_name in linear_attn_params:
    # Strip model. prefix
    base = hf_name.replace("model.layers.0.linear_attn.", "")
    if hf_name.endswith(".weight"):
        base_name = hf_name.rsplit(".", 1)[0]
    elif hf_name.endswith("_bias"):
        base_name = hf_name.rsplit(".", 1)[0]
    else:
        base_name = hf_name
    gguf_name = text_name_map.get_name(base_name)
    print(f"  {hf_name} -> {gguf_name}")

# Create dummy model and check state_dict
print("\n=== Dummy model state_dict (layer 0 linear_attn) ===")
with torch.device("meta"):
    dummy_model = AutoModelForCausalLM.from_config(text_config, trust_remote_code=True)
state_dict = dummy_model.state_dict()
for name in sorted(state_dict.keys()):
    if "layers.0.linear_attn" in name:
        print(f"  {name}: {state_dict[name].shape}")

# Check _checkpoint_conversion_mapping
ckpt_map = getattr(dummy_model, "_checkpoint_conversion_mapping", None)
print(f"\n_checkpoint_conversion_mapping: {ckpt_map}")

# Build the complete gguf_to_hf_name_map (simulating the plugin's build_name_map)
print("\n=== Building complete gguf_to_hf_name_map ===")
gguf_to_hf_name_map = {}

# Manual mappings from our patches
num_layers = text_config.num_hidden_layers
for idx in range(num_layers):
    gguf_to_hf_name_map[f"blk.{idx}.ffn_down_exps.weight"] = f"model.layers.{idx}.mlp.experts.0.down_proj.weight"
    gguf_to_hf_name_map[f"blk.{idx}.ffn_gate_exps.weight"] = f"model.layers.{idx}.mlp.experts.0.gate_proj.weight"
    gguf_to_hf_name_map[f"blk.{idx}.ffn_up_exps.weight"] = f"model.layers.{idx}.mlp.experts.0.up_proj.weight"
    # linear_attn specific
    gguf_to_hf_name_map[f"blk.{idx}.ssm_dt.bias"] = f"model.layers.{idx}.linear_attn.dt_bias"
    gguf_to_hf_name_map[f"blk.{idx}.attn_qkv.weight"] = f"model.layers.{idx}.linear_attn.in_proj_qkv.weight"

# Use gguf library's text_name_map for the rest
for hf_name in state_dict:
    base_name = hf_name
    if base_name.startswith("model."):
        base_name = base_name[6:]  # strip model. prefix
    if base_name.endswith(".weight"):
        base, suffix = base_name.rsplit(".", 1)
    elif base_name.endswith(".bias"):
        base, suffix = base_name.rsplit(".", 1)
    else:
        base, suffix = base_name, ""
        if base.endswith("_weight"):
            base = base[:-7]
            suffix = "weight"

    gguf_name = text_name_map.get_name(base)
    if gguf_name is not None:
        full_gguf = gguf_name + "." + suffix if suffix else gguf_name
        if full_gguf not in gguf_to_hf_name_map:
            gguf_to_hf_name_map[full_gguf] = hf_name

# Check which state_dict entries are NOT mapped
mapped_hf_names = set(gguf_to_hf_name_map.values())
unmapped = []
for hf_name in state_dict:
    if hf_name not in mapped_hf_names:
        # Check if it's a sideload param (experts)
        import regex
        is_sideload = False
        for idx in range(num_layers):
            p = regex.compile(f"model\\.layers\\.{idx}\\.mlp\\.experts\\.[0-9]+\\.(gate|up|down)_proj\\.weight")
            if p.fullmatch(hf_name):
                is_sideload = True
                break
        if not is_sideload:
            unmapped.append(hf_name)

print(f"\nTotal state_dict entries: {len(state_dict)}")
print(f"Mapped: {len(mapped_hf_names)}")
print(f"Unmapped (non-sideload): {len(unmapped)}")
if unmapped:
    print("\nUnmapped params (first 30):")
    for name in sorted(unmapped)[:30]:
        print(f"  {name}")

# Check which GGUF tensors are NOT mapped
mapped_gguf_names = set(gguf_to_hf_name_map.keys())
unmapped_gguf = []
for name in gguf_tensor_names:
    if name not in mapped_gguf_names:
        unmapped_gguf.append(name)

print(f"\nTotal GGUF tensors: {len(gguf_tensor_names)}")
print(f"Mapped: {len(mapped_gguf_names)}")
print(f"Unmapped GGUF tensors: {len(unmapped_gguf)}")
if unmapped_gguf:
    print("\nUnmapped GGUF tensors (first 30):")
    for name in sorted(unmapped_gguf)[:30]:
        print(f"  {name}")

# Show layer 0 mappings specifically
print("\n=== Layer 0 mappings ===")
for gguf_name in sorted(gguf_to_hf_name_map.keys()):
    if gguf_name.startswith("blk.0."):
        print(f"  {gguf_name} -> {gguf_to_hf_name_map[gguf_name]}")
