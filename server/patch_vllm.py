"""Patch vLLM's maybe_override_with_speculators to handle GGUF files gracefully.

The function tries to load a config.json from the model path, but for GGUF files
this fails because the GGUF file is not valid JSON. This patch makes it return early
for .gguf files.
"""
import sys
from pathlib import Path

config_file = Path("/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm/transformers_utils/config.py")

if not config_file.exists():
    print(f"ERROR: vLLM config.py not found at {config_file}")
    sys.exit(1)

content = config_file.read_text()

# Check if already patched
if "# GGUF_PATCH_START" in content:
    print("Already patched, skipping.")
    sys.exit(0)

# The original function signature:
# def maybe_override_with_speculators(
#     model: str,
#     ...
# We need to add an early return for .gguf files

old_code = '''    kwargs["local_files_only"] = huggingface_hub.constants.HF_HUB_OFFLINE
    config_dict, _ = PretrainedConfig.get_config_dict(
        model,
        revision=revision,
        token=hf_token,
        **without_trust_remote_code(kwargs),
    )'''

new_code = '''    # GGUF_PATCH_START: Skip config loading for GGUF files
    # GGUF files don't have a config.json, vLLM extracts config from GGUF metadata
    if model.endswith(".gguf"):
        return model, tokenizer, vllm_speculative_config
    # GGUF_PATCH_END
    kwargs["local_files_only"] = huggingface_hub.constants.HF_HUB_OFFLINE
    config_dict, _ = PretrainedConfig.get_config_dict(
        model,
        revision=revision,
        token=hf_token,
        **without_trust_remote_code(kwargs),
    )'''

if old_code not in content:
    print("ERROR: Could not find the original code to patch.")
    print("The function may have been updated in this version of vLLM.")
    sys.exit(1)

patched_content = content.replace(old_code, new_code)
config_file.write_text(patched_content)
print("SUCCESS: Patched maybe_override_with_speculators to handle GGUF files")
