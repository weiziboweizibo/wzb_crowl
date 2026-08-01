"""检查Qwen3.5 MoE的state_dict和_checkpoint_conversion_mapping"""
import os
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

from transformers import AutoConfig, AutoModelForCausalLM
import torch

# 加载config
config = AutoConfig.from_pretrained("Qwen/Qwen3.6-35B-A3B", trust_remote_code=True)
text_config = config.get_text_config()
print(f"config.model_type: {config.model_type}")
print(f"text_config.model_type: {text_config.model_type}")
print(f"text_config.architectures: {getattr(text_config, 'architectures', None)}")

# 创建dummy model
with torch.device("meta"):
    dummy_model = AutoModelForCausalLM.from_config(text_config, trust_remote_code=True)

print(f"\ndummy_model type: {type(dummy_model)}")
print(f"dummy_model class: {dummy_model.__class__.__name__}")

# 检查_checkpoint_conversion_mapping
checkpoint_map = getattr(dummy_model, "_checkpoint_conversion_mapping", None)
print(f"\n_checkpoint_conversion_mapping exists: {checkpoint_map is not None}")
if checkpoint_map:
    print(f"  length: {len(checkpoint_map)}")
    print(f"  first 30 entries:")
    for i, (k, v) in enumerate(list(checkpoint_map.items())[:30]):
        print(f"    {k!r} -> {v!r}")

# 检查state_dict
state_dict = dummy_model.state_dict()
print(f"\nstate_dict length: {len(state_dict)}")
print(f"\nFirst 30 state_dict keys:")
for i, k in enumerate(list(state_dict.keys())[:30]):
    print(f"  {k}")

# 检查layer 0的所有keys
print(f"\nLayer 0 keys:")
for k in state_dict:
    if "model.layers.0." in k:
        print(f"  {k}")

# 检查layer 3 (attention layer)的所有keys
print(f"\nLayer 3 keys (attention layer):")
for k in state_dict:
    if "model.layers.3." in k:
        print(f"  {k}")

# 检查lm_head和embed
print(f"\nlm_head/embed keys:")
for k in state_dict:
    if "lm_head" in k or "embed" in k or "model.norm" in k or "model.embed" in k:
        print(f"  {k}")
