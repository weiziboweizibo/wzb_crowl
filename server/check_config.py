"""检查 Qwen3_5MoeConfig 的属性结构"""
from transformers import AutoConfig
import os

os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"

print("=== 加载 Qwen3_5MoeConfig ===")
try:
    config = AutoConfig.from_pretrained("Qwen/Qwen3.6-35B-A3B", trust_remote_code=True)
    print(f"Config 类型: {type(config).__name__}")
    print(f"model_type: {config.model_type}")
    print(f"num_hidden_layers: {getattr(config, 'num_hidden_layers', 'NOT FOUND')}")
    print(f"text_config: {getattr(config, 'text_config', 'NOT FOUND')}")

    if hasattr(config, 'text_config'):
        tc = config.text_config
        print(f"\ntext_config 类型: {type(tc).__name__}")
        print(f"text_config.model_type: {tc.model_type}")
        print(f"text_config.num_hidden_layers: {tc.num_hidden_layers}")
        print(f"text_config.num_experts: {getattr(tc, 'num_experts', 'NOT FOUND')}")

    print("\n=== 所有属性 ===")
    for attr in sorted(dir(config)):
        if not attr.startswith('_') and not callable(getattr(config, attr, None)):
            val = getattr(config, attr, None)
            if not isinstance(val, (dict, list)):
                print(f"  {attr}: {val}")
except Exception as e:
    print(f"错误: {e}")
    import traceback
    traceback.print_exc()
