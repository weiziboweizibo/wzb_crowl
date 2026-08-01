"""检查gguf库中qwen35moe架构的tensor name mapping"""
import gguf
from gguf.tensor_mapping import TensorNameMap

# 查找qwen35moe架构
arch = None
for key, value in gguf.MODEL_ARCH_NAMES.items():
    if value == "qwen35moe":
        arch = key
        print(f"Found arch: {key} = {value}")
        break

# 获取tensor name map (2层用于测试)
name_map = gguf.get_tensor_name_map(arch, 2)
print(f"\nTensor name map type: {type(name_map)}")

# 打印map中所有的映射关系
print("\n=== TensorNameMap 内部映射 (block 0 和 1) ===")
# TensorNameMap 有 mapping 属性
if hasattr(name_map, "mapping"):
    mapping = name_map.mapping
    print(f"mapping type: {type(mapping)}, len: {len(mapping)}")
    for hf_name, gguf_names in mapping.items():
        print(f"  HF: {hf_name} -> GGUF: {gguf_names}")

# 检查特定的tensor name
print("\n=== 检查特定tensor name的映射 ===")
test_names = [
    "model.layers.0.linear_attn.dt_bias",
    "model.layers.0.linear_attn.A_log",
    "model.layers.0.linear_attn.conv1d.weight",
    "model.layers.0.linear_attn.norm.weight",
    "model.layers.0.linear_attn.out_proj.weight",
    "model.layers.0.linear_attn.in_proj_qkv.weight",
    "model.layers.0.linear_attn.in_proj_z.weight",
    "model.layers.0.linear_attn.in_proj_b.weight",
    "model.layers.0.linear_attn.in_proj_a.weight",
    "model.layers.0.mlp.shared_expert.gate_proj.weight",
    "model.layers.0.mlp.shared_expert.up_proj.weight",
    "model.layers.0.mlp.shared_expert.down_proj.weight",
    "model.layers.0.mlp.shared_expert_gate.weight",
    "model.layers.0.mlp.gate.weight",
    "model.layers.0.input_layernorm.weight",
    "model.layers.0.post_attention_layernorm.weight",
]
for name in test_names:
    # TensorNameMap.get_name 返回对应的 gguf tensor name
    result = name_map.get_name(name)
    print(f"  {name} -> {result}")
