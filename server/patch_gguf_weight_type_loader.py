#!/usr/bin/env python3
"""
Patch for vllm-gguf-plugin's params.py

Fix: _gguf_weight_type_loader_v2 doesn't handle tuple shard_ids.

Problem:
  When loading weight_type parameters for fused modules like in_proj_qkvz
  (which fuses in_proj_qkv with shard_id=(0,1,2) and in_proj_z with shard_id=3),
  the tuple shard_id is passed to base_loader (MergedColumnParallelLinear.weight_loader_v2),
  which then calls _load_fused_module_from_checkpoint. That method accesses param.output_dim,
  but GGUFUninitializedWeightTypeParameter doesn't have this attribute, causing:
    AttributeError: 'GGUFUninitializedWeightTypeParameter' object has no attribute 'output_dim'

Fix:
  When loaded_shard_id is a tuple, store the weight_type for each individual shard
  instead of calling the base_loader. Weight_type is a scalar (uint8), so we just
  need to store it for each shard_id in the tuple.
"""
import re
import sys

PARAMS_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/quantization/params.py"

# The original function body
OLD_CODE = """    def _gguf_weight_type_loader_v2(param, loaded_weight, loaded_shard_id=None):
        if loaded_shard_id is None and hasattr(param, "_store"):
            param._store(loaded_weight)
            return
        base_loader(param, loaded_weight, loaded_shard_id)"""

# The fixed function body
NEW_CODE = """    def _gguf_weight_type_loader_v2(param, loaded_weight, loaded_shard_id=None):
        if loaded_shard_id is None and hasattr(param, "_store"):
            param._store(loaded_weight)
            return
        if isinstance(loaded_shard_id, tuple):
            # For fused modules with tuple shard_ids (e.g. in_proj_qkvz
            # which fuses in_proj_qkv (shards 0,1,2) and in_proj_z (shard 3)),
            # store the weight_type for each individual shard.
            # The base_loader would call _load_fused_module_from_checkpoint
            # which accesses param.output_dim, but weight_type parameters
            # don't have this attribute.
            for sid in loaded_shard_id:
                param._store(loaded_weight, shard_id=sid)
            return
        base_loader(param, loaded_weight, loaded_shard_id)"""


def main():
    with open(PARAMS_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if NEW_CODE.strip() in content:
        print("Patch already applied!")
        return 0

    if OLD_CODE not in content:
        # Try with different whitespace
        old_pattern = re.escape(OLD_CODE.strip())
        if not re.search(old_pattern, content, re.DOTALL):
            print("ERROR: Could not find the original code to patch!")
            print("Looking for:")
            print(OLD_CODE[:200])
            return 1

    content = content.replace(OLD_CODE, NEW_CODE)

    with open(PARAMS_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch applied successfully!")
    print("Modified: _gguf_weight_type_loader_v2 to handle tuple shard_ids")
    return 0


if __name__ == "__main__":
    sys.exit(main())
