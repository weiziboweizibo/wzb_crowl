#!/usr/bin/env python3
"""Patch qwen3_5.py to fix GGUF weight loading for Qwen3.5 MoE.

The issue: GGUF plugin outputs weights with HF names like 'model.layers.X...'
but the multimodal model class expects 'language_model.model.layers.X...'.
The parent's hf_to_vllm_mapper only maps 'model.language_model.' -> 'language_model.model.'
but not 'model.' -> 'language_model.model.'.

This patch adds a hf_to_vllm_mapper override that includes the 'model.' prefix mapping.
"""
import sys

FILE = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm/model_executor/models/qwen3_5.py"

with open(FILE, "r") as f:
    content = f.read()

# 1. Add WeightsMapper to imports
old_import = """from .utils import (
    AutoWeightsLoader,
    PPMissingLayer,
    _merge_multimodal_embeddings,
    extract_layer_index,
    is_pp_missing_parameter,
    make_empty_intermediate_tensors_factory,
    make_layers,
    maybe_prefix,
)"""

new_import = """from .utils import (
    AutoWeightsLoader,
    PPMissingLayer,
    WeightsMapper,
    _merge_multimodal_embeddings,
    extract_layer_index,
    is_pp_missing_parameter,
    make_empty_intermediate_tensors_factory,
    make_layers,
    maybe_prefix,
)"""

if old_import not in content:
    print("ERROR: Could not find import block to patch")
    sys.exit(1)
content = content.replace(old_import, new_import)
print("OK: Added WeightsMapper to imports")

# 2. Add hf_to_vllm_mapper override to Qwen3_5ForConditionalGeneration
old_class = """class Qwen3_5ForConditionalGeneration(Qwen3VLForConditionalGeneration, IsHybrid):
    # Qwen3.5 does not support multimodal pruning (EVS).
    supports_multimodal_pruning = False

    packed_modules_mapping = Qwen3VLForConditionalGeneration.packed_modules_mapping | {
        "in_proj_qkvz": ["in_proj_qkv", "in_proj_z"],
        "in_proj_ba": ["in_proj_b", "in_proj_a"],
    }"""

new_class = """class Qwen3_5ForConditionalGeneration(Qwen3VLForConditionalGeneration, IsHybrid):
    # Qwen3.5 does not support multimodal pruning (EVS).
    supports_multimodal_pruning = False

    packed_modules_mapping = Qwen3VLForConditionalGeneration.packed_modules_mapping | {
        "in_proj_qkvz": ["in_proj_qkv", "in_proj_z"],
        "in_proj_ba": ["in_proj_b", "in_proj_a"],
    }

    # Override hf_to_vllm_mapper to handle GGUF weight loading.
    # GGUF plugin outputs HF names like 'model.layers.X...' (text-only dummy model),
    # but the multimodal model class expects 'language_model.model.layers.X...'.
    # The parent's mapper only handles 'model.language_model.' -> 'language_model.model.'
    # We add 'model.' -> 'language_model.model.' as a fallback (applied last).
    # WeightsMapper applies all matching prefixes sequentially, and after replacing
    # 'model.visual.' -> 'visual.' or 'model.language_model.' -> 'language_model.model.',
    # the key no longer starts with 'model.', so no double-mapping occurs.
    hf_to_vllm_mapper = WeightsMapper(
        orig_to_new_prefix={
            "model.visual.": "visual.",
            "lm_head.": "language_model.lm_head.",
            "model.language_model.": "language_model.model.",
            "model.": "language_model.model.",
        }
    )"""

if old_class not in content:
    print("ERROR: Could not find class block to patch")
    # Try to find a partial match
    import re
    match = re.search(r'class Qwen3_5ForConditionalGeneration.*?packed_modules_mapping.*?\}', content, re.DOTALL)
    if match:
        print(f"Found partial match at position {match.start()}-{match.end()}")
        print(f"Content: {match.group()[:200]}...")
    sys.exit(1)
content = content.replace(old_class, new_class)
print("OK: Added hf_to_vllm_mapper override to Qwen3_5ForConditionalGeneration")

with open(FILE, "w") as f:
    f.write(content)
print("DONE: File patched successfully")
