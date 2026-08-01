"""Patch vLLM's get_hf_image_processor_config to handle GGUF files.

GGUF files don't have image processor configs. This patch returns an empty dict
for .gguf files, allowing vLLM to proceed with text-only loading.
"""
import sys
from pathlib import Path

config_file = Path("/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm/transformers_utils/config.py")

if not config_file.exists():
    print(f"ERROR: vLLM config.py not found at {config_file}")
    sys.exit(1)

content = config_file.read_text()

# Check if already patched
if "# GGUF_IMG_PATCH" in content:
    print("Image processor patch already applied, skipping.")
    sys.exit(0)

old_code = '''def get_hf_image_processor_config(
    model: str | Path,
    hf_token: bool | str | None = None,
    revision: str | None = None,
    **kwargs,
) -> dict[str, Any]:
    # ModelScope does not provide an interface for image_processor
    if envs.VLLM_USE_MODELSCOPE:
        return dict()
    return get_image_processor_config(
        model, token=hf_token, revision=revision, **kwargs
    )'''

new_code = '''def get_hf_image_processor_config(
    model: str | Path,
    hf_token: bool | str | None = None,
    revision: str | None = None,
    **kwargs,
) -> dict[str, Any]:
    # GGUF_IMG_PATCH: Skip image processor config for GGUF files
    if isinstance(model, (str, Path)) and str(model).endswith(".gguf"):
        return dict()
    # GGUF_IMG_PATCH_END
    # ModelScope does not provide an interface for image_processor
    if envs.VLLM_USE_MODELSCOPE:
        return dict()
    return get_image_processor_config(
        model, token=hf_token, revision=revision, **kwargs
    )'''

if old_code not in content:
    print("ERROR: Could not find the original get_hf_image_processor_config code.")
    sys.exit(1)

patched_content = content.replace(old_code, new_code)
config_file.write_text(patched_content)
print("SUCCESS: Patched get_hf_image_processor_config to handle GGUF files")
