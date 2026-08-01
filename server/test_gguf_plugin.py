"""测试 vllm-gguf-plugin 的注册和加载"""
import sys

# 1. 先检查插件模块是否可以导入
print("=== 步骤1: 检查插件模块 ===")
try:
    import vllm_gguf_plugin
    print(f"插件模块路径: {vllm_gguf_plugin.__file__}")
    print(f"插件模块属性: {[x for x in dir(vllm_gguf_plugin) if not x.startswith('_')]}")
except ImportError as e:
    print(f"无法导入 vllm_gguf_plugin: {e}")
    sys.exit(1)

# 2. 手动调用 register 函数
print("\n=== 步骤2: 手动调用 register ===")
try:
    if hasattr(vllm_gguf_plugin, 'register'):
        vllm_gguf_plugin.register()
        print("register() 调用成功")
    else:
        print("插件没有 register 函数")
except Exception as e:
    print(f"register() 失败: {e}")
    import traceback
    traceback.print_exc()

# 3. 检查是否注册了 gguf load format
print("\n=== 步骤3: 检查 load format 注册 ===")
from vllm.model_executor.model_loader import _LOAD_FORMAT_TO_MODEL_LOADER, get_model_loader
from vllm.config.load import LoadConfig

print(f"已注册的 load formats: {list(_LOAD_FORMAT_TO_MODEL_LOADER.keys())}")

if "gguf" in _LOAD_FORMAT_TO_MODEL_LOADER:
    print("\n=== 步骤4: 测试 GGUF loader ===")
    lc = LoadConfig(load_format="gguf")
    loader = get_model_loader(lc)
    print(f"GGUF loader class: {type(loader).__name__}")
    print("SUCCESS: GGUF is now supported!")
else:
    print("\nFAIL: gguf 仍未注册")
    # 尝试使用 vllm 的插件加载机制
    print("\n=== 尝试使用 vllm 插件加载机制 ===")
    try:
        from vllm.plugins import load_general_plugins
        load_general_plugins()
        print("load_general_plugins() 调用成功")
        print(f"注册后 load formats: {list(_LOAD_FORMAT_TO_MODEL_LOADER.keys())}")
    except Exception as e:
        print(f"load_general_plugins() 失败: {e}")
        import traceback
        traceback.print_exc()
