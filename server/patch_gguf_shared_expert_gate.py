#!/usr/bin/env python3
"""
Patch for vllm-gguf-plugin's default.py

Fix: shared_expert_gate weight shape mismatch.

Problem:
  The GGUF tensor 'ffn_gate_inp_shexp' (shared_expert_gate in HF) is stored
  as 1D [2048], but the model parameter is 2D [1, 2048] because shared_expert_gate
  is a ReplicatedLinear layer with output_size=1, input_size=2048.

  This causes:
    AssertionError: Tried to load weights of size torch.Size([2048])
    to a parameter of size torch.Size([1, 2048])

Fix:
  Override transform_weight in GGUFWeightsAdapter to reshape 1D
  shared_expert_gate weights to 2D [1, -1].
"""
import sys

DEFAULT_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/weights_adapter/default.py"

# The transform_weight method to add to GGUFWeightsAdapter
# We need to add this method after the existing methods in the class

OLD_MARKER = "    def map_weights("

NEW_CODE = '''    def transform_weight(
        self,
        hf_name: str,
        weight: torch.Tensor,
    ) -> torch.Tensor:
        """Transform one loaded weight.

        Reshape shared_expert_gate from 1D [N] to 2D [1, N] to match the
        model parameter shape. In GGUF, ffn_gate_inp_shexp is stored as 1D,
        but the model's shared_expert_gate is a ReplicatedLinear with
        output_size=1, so its weight is 2D [1, N].
        """
        if "shared_expert_gate" in hf_name and weight.ndim == 1:
            weight = weight.reshape(1, -1)
        return weight

    def map_weights('''

def main():
    with open(DEFAULT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if "def transform_weight" in content and "shared_expert_gate" in content:
        print("Patch already applied!")
        return 0

    if OLD_MARKER not in content:
        print("ERROR: Could not find the marker to insert the method!")
        return 1

    content = content.replace(OLD_MARKER, NEW_CODE, 1)

    with open(DEFAULT_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch applied successfully!")
    print("Added: transform_weight method to handle shared_expert_gate reshape")
    return 0


if __name__ == "__main__":
    sys.exit(main())
