"""Check vLLM supported architectures."""
from vllm.model_executor.models.registry import ModelRegistry

models = ModelRegistry.get_supported_archs()
qwen_models = [m for m in models if "qwen" in m.lower()]
print("Qwen models:")
for m in sorted(qwen_models):
    print(f"  {m}")
print(f"\nTotal models: {len(models)}")

# Check if qwen35moe is supported
print(f"\nqwen35moe supported: {'qwen35moe' in models}")
print(f"qwen3moe supported: {'qwen3moe' in models}")
print(f"qwen2moe supported: {'qwen2moe' in models}")
