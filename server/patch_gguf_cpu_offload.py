#!/usr/bin/env python3
"""
Patch for vllm-gguf-plugin's loader.py (v2)

Fix: GGUF loader creates model on GPU and loads all weights to GPU,
causing CUDA OOM when model size > GPU memory (e.g. 18GB model on 16GB GPU).

The fix: When cpu_offload_gb > 0, create and load the model on CPU first,
then let vLLM's UVAOffloader handle GPU access via Unified Virtual Addressing.
"""
import sys

LOADER_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/loader.py"

OLD_CODE = """    def load_model(
        self, vllm_config: VllmConfig, model_config: ModelConfig, prefix: str = ""
    ) -> nn.Module:
        device_config = vllm_config.device_config
        adapter = self._prepare_adapter(model_config)
        vllm_config.model_config.hf_config = model_config.hf_config
        logger.debug(
            "GGUF unquantized modules: %s", adapter.load_spec.unquantized_modules
        )
        vllm_config.quant_config = cast(GGUFConfig, vllm_config.quant_config)
        vllm_config.quant_config.unquantized_modules.extend(
            adapter.load_spec.unquantized_modules
        )

        target_device = torch.device(device_config.device)

        # Check if CPU offloading is enabled
        # offload_config.uva.cpu_offload_gb is the UVA offload amount
        offload_config = getattr(vllm_config, 'offload_config', None)
        uva_config = getattr(offload_config, 'uva', None) if offload_config else None
        cpu_offload_gb = getattr(uva_config, 'cpu_offload_gb', 0) if uva_config else 0
        if cpu_offload_gb and cpu_offload_gb > 0:
            # When CPU offloading is enabled, load model on CPU first
            # to avoid CUDA OOM during weight loading.
            # The UVAOffloader will handle GPU access via UVA.
            logger.info(
                "GGUF: Loading model on CPU (cpu_offload_gb=%s) "
                "to avoid GPU OOM, UVA will provide GPU access",
                cpu_offload_gb,
            )
            with set_default_torch_dtype(model_config.dtype):
                # Create model on CPU
                with torch.device("cpu"):
                    model = initialize_model(
                        vllm_config=vllm_config, prefix=prefix
                    )
                # Load weights on CPU
                model.load_weights(
                    adapter.prepare_weights(model_config),
                )
                process_weights_after_loading(
                    model, model_config, torch.device("cpu")
                )
            return model
        else:
            with set_default_torch_dtype(model_config.dtype):
                with target_device:
                    model = initialize_model(
                        vllm_config=vllm_config, prefix=prefix
                    )
                model.load_weights(
                    adapter.prepare_weights(model_config),
                )
                process_weights_after_loading(
                    model, model_config, target_device
                )
            return model"""

# This is what we expect to find (the original or previously patched v1)
FIND_MARKER = "GGUF: Loading model on CPU"


def main():
    with open(LOADER_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Check if the v2 patch is already applied (has the correct uva_config path)
    if "uva_config" in content and "cpu_offload_gb" in content:
        print("Patch v2 already applied!")
        return 0

    # If v1 patch was applied (has the old getattr path), replace it
    if FIND_MARKER in content:
        # Replace the old cpu_offload_gb check with the new one
        old_check = """        # Check if CPU offloading is enabled
        cpu_offload_gb = getattr(
            getattr(vllm_config, 'offload_config', None),
            'cpu_offload_gb', 0
        )"""
        new_check = """        # Check if CPU offloading is enabled
        # offload_config.uva.cpu_offload_gb is the UVA offload amount
        offload_config = getattr(vllm_config, 'offload_config', None)
        uva_config = getattr(offload_config, 'uva', None) if offload_config else None
        cpu_offload_gb = getattr(uva_config, 'cpu_offload_gb', 0) if uva_config else 0"""

        if old_check in content:
            content = content.replace(old_check, new_check, 1)
            print("Updated v1 patch to v2 (fixed cpu_offload_gb path)")
        else:
            print("v1 patch marker found but old check not found. Manual inspection needed.")
            return 1
    else:
        # Apply fresh patch - find and replace the original load_model method
        ORIGINAL_CODE = """    def load_model(
        self, vllm_config: VllmConfig, model_config: ModelConfig, prefix: str = ""
    ) -> nn.Module:
        device_config = vllm_config.device_config
        adapter = self._prepare_adapter(model_config)
        vllm_config.model_config.hf_config = model_config.hf_config
        logger.debug(
            "GGUF unquantized modules: %s", adapter.load_spec.unquantized_modules
        )
        vllm_config.quant_config = cast(GGUFConfig, vllm_config.quant_config)
        vllm_config.quant_config.unquantized_modules.extend(
            adapter.load_spec.unquantized_modules
        )

        target_device = torch.device(device_config.device)
        with set_default_torch_dtype(model_config.dtype):
            with target_device:
                model = initialize_model(vllm_config=vllm_config, prefix=prefix)
            model.load_weights(
                adapter.prepare_weights(model_config),
            )
            process_weights_after_loading(model, model_config, target_device)
        return model"""

        if ORIGINAL_CODE not in content:
            print("ERROR: Could not find original load_model code!")
            return 1

        content = content.replace(ORIGINAL_CODE, OLD_CODE, 1)
        print("Applied fresh v2 patch")

    with open(LOADER_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch v2 applied successfully!")
    print("Fixed: cpu_offload_gb path -> offload_config.uva.cpu_offload_gb")
    return 0


if __name__ == "__main__":
    sys.exit(main())
