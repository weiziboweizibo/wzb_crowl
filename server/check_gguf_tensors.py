"""列出GGUF文件中的所有tensor名称"""
import gguf

gguf_file = "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
reader = gguf.GGUFReader(gguf_file)

print(f"Total tensors: {len(reader.tensors)}")
print("\n=== All tensor names (first 100) ===")
for i, tensor in enumerate(reader.tensors[:100]):
    print(f"  {i}: {tensor.name} (type={tensor.tensor_type}, shape={tensor.shape})")

print(f"\n=== Linear_attn related tensors (layer 0) ===")
for tensor in reader.tensors:
    if "blk.0." in tensor.name and ("ssm" in tensor.name or "attn" in tensor.name or "linear" in tensor.name):
        print(f"  {tensor.name} (type={tensor.tensor_type}, shape={tensor.shape})")

print(f"\n=== Shared expert tensors (layer 0) ===")
for tensor in reader.tensors:
    if "blk.0." in tensor.name and "shexp" in tensor.name:
        print(f"  {tensor.name} (type={tensor.tensor_type}, shape={tensor.shape})")

print(f"\n=== All unique tensor name patterns ===")
patterns = set()
for tensor in reader.tensors:
    # Replace layer index with N
    import re
    pattern = re.sub(r"blk\.\d+\.", "blk.N.", tensor.name)
    patterns.add(pattern)
for p in sorted(patterns):
    print(f"  {p}")
