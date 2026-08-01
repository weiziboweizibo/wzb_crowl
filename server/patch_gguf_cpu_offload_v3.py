#!/usr/bin/env python3
"""
Patch v3 for vllm-gguf-plugin's loader.py

Fix: When cpu_offload_gb > 0, load model on CPU, then create UVA views
for GPU access. This avoids CUDA OOM during weight loading while still
providing GPU access via Unified Virtual Addressing.

The UVAOffloader's wrap_modules() skips modules already on CPU (line 71),
so we need to manually create UVA views after loading.
"""
import sys

LOADER_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/loader.py"

# The code to find (v2 patch with uva_config)
OLD_MARKER = """            with set_default_torch_dtype(model_config.dtype):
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
            return model"""

NEW_MARKER = """            with set_default_torch_dtype(model_config.dtype):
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

                # Create UVA views for GPU access
                # The UVAOffloader skips modules already on CPU,
                # so we manually create CUDA views of the CPU tensors.
                # This allows the GPU to directly access CPU memory via UVA.
                try:
                    from vllm.utils.torch_utils import get_accelerator_view_from_cpu_tensor
                    from vllm.utils.platform_utils import is_uva_available
                    uva_available = is_uva_available()
                    gpu_device = torch.device(device_config.device)
                    offloaded = 0
                    max_bytes = int(cpu_offload_gb * 1024**3)
                    for name, p in model.named_parameters():
                        if p.data.numel() == 0:
                            continue
                        param_bytes = p.data.numel() * p.data.element_size()
                        if uva_available:
                            # Pin memory for faster UVA access
                            try:
                                if not p.data.is_pinned():
                                    p.data = p.data.pin_memory()
                            except Exception:
                                pass
                            # Create CUDA view of CPU tensor
                            p.data = get_accelerator_view_from_cpu_tensor(p.data)
                            p._vllm_is_uva_offloaded = True
                        else:
                            # Without UVA, move params to GPU up to budget
                            if offloaded + param_bytes > max_bytes:
                                continue
                            p.data = p.data.to(device=gpu_device)
                            offloaded += param_bytes
                    from vllm.utils.mem_utils import format_gib
                    logger.info(
                        "GGUF: Created UVA views for GPU access "
                        "(uva_available=%s, offloaded=%s)",
                        uva_available,
                        format_gib(offloaded) if not uva_available else "all (UVA)",
                    )
                except Exception as e:
                    logger.warning("GGUF: Failed to create UVA views: %s", e)
            return model"""


def main():
    with open(LOADER_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if "Created UVA views for GPU access" in content:
        print("Patch v3 already applied!")
        return 0

    if OLD_MARKER not in content:
        print("ERROR: Could not find v2 patch code to update!")
        print("Looking for:")
        print(OLD_MARKER[:200])
        return 1

    content = content.replace(OLD_MARKER, NEW_MARKER, 1)

    with open(LOADER_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch v3 applied successfully!")
    print("Added: UVA view creation after CPU weight loading")
    return 0


if __name__ == "__main__":
    sys.exit(main())
