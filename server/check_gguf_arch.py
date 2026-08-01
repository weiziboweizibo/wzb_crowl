"""检查 gguf 库中的模型架构定义"""
import gguf

print("=== Qwen 相关的 MODEL_ARCH_NAMES ===")
for arch, name in gguf.MODEL_ARCH_NAMES.items():
    if "qwen" in str(name).lower():
        print(f"  Arch: {arch}, Name: {name}")

print("\n=== Qwen 相关的 MODEL_ARCH ===")
for attr in dir(gguf.MODEL_ARCH):
    if "QWEN" in attr.upper():
        val = getattr(gguf.MODEL_ARCH, attr)
        print(f"  MODEL_ARCH.{attr} = {val}")

print("\n=== 检查 qwen3_5_moe ===")
print(f"MODEL_ARCH_NAMES 中有 qwen3_5_moe: {'qwen3_5_moe' in gguf.MODEL_ARCH_NAMES.values()}")
print(f"MODEL_ARCH_NAMES 中有 qwen35moe: {'qwen35moe' in gguf.MODEL_ARCH_NAMES.values()}")

# 查找所有包含 3_5 或 35 的
print("\n=== 包含 3_5 或 35 的架构 ===")
for arch, name in gguf.MODEL_ARCH_NAMES.items():
    if "3_5" in str(name) or "35" in str(name):
        print(f"  Arch: {arch}, Name: {name}")
