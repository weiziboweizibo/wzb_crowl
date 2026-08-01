#!/usr/bin/env python3
"""
Patch for vllm-gguf-plugin's default.py

Fix: conv1d weight shape mismatch (2D vs 3D).

Problem:
  The GGUF tensor 'ssm_conv1d.weight' is stored as 2D [4, 8192], but the
  model parameter 'model.layers.X.linear_attn.conv1d.weight' is 3D
  [8192, 1, 4] (Conv1D expects [in_channels, 1, kernel_size]).

  This causes:
    RuntimeError: The expanded size of the tensor (1) must match the
    existing size (2048) at non-singleton dimension 1.
    Target sizes: [2048, 1, 4]. Tensor sizes: [2048, 4]

Fix:
  Update transform_weight in GGUFWeightsAdapter to transpose the 2D
  conv1d weight [kernel, dim] -> [dim, kernel] and unsqueeze the middle
  dimension -> [dim, 1, kernel].

  This patch is idempotent and also ensures shared_expert_gate handling
  remains in place (in case the previous patch was applied separately).
"""
import sys

DEFAULT_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/weights_adapter/default.py"

# The full updated transform_weight method (replaces any existing version)
NEW_METHOD = '''    def transform_weight(
        self,
        hf_name: str,
        weight: torch.Tensor,
    ) -> torch.Tensor:
        """Transform one loaded weight.

        Reshape shared_expert_gate from 1D [N] to 2D [1, N] to match the
        model parameter shape. In GGUF, ffn_gate_inp_shexp is stored as 1D,
        but the model's shared_expert_gate is a ReplicatedLinear with
        output_size=1, so its weight is 2D [1, N].

        Reshape conv1d weight from 2D [kernel, dim] to 3D [dim, 1, kernel].
        In GGUF, ssm_conv1d is stored as 2D [4, 8192], but the model's
        conv1d.weight is 3D [8192, 1, 4].
        """
        if "shared_expert_gate" in hf_name and weight.ndim == 1:
            weight = weight.reshape(1, -1)
        if "conv1d.weight" in hf_name and weight.ndim == 2:
            # GGUF: [kernel_size, dim] e.g. [4, 8192]
            # Model: [dim, 1, kernel_size] e.g. [8192, 1, 4]
            weight = weight.T.unsqueeze(1)
        return weight
'''


def main():
    with open(DEFAULT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    # Check if conv1d handling is already in place
    if "conv1d.weight" in content and "weight.T.unsqueeze(1)" in content:
        print("Patch already applied (conv1d handling present)!")
        return 0

    if "def transform_weight" not in content:
        # transform_weight doesn't exist yet - insert it before map_weights
        marker = "    def map_weights("
        if marker not in content:
            print("ERROR: Could not find 'map_weights' to insert transform_weight!")
            return 1
        content = content.replace(marker, NEW_METHOD + "\n" + marker, 1)
        print("Inserted new transform_weight method (shared_expert_gate + conv1d).")
    else:
        # Replace existing transform_weight method entirely
        # Find the method boundaries
        start_marker = "    def transform_weight("
        end_marker = "    def map_weights("

        start_idx = content.find(start_marker)
        if start_idx == -1:
            print("ERROR: Could not find start of transform_weight!")
            return 1

        end_idx = content.find(end_marker, start_idx)
        if end_idx == -1:
            print("ERROR: Could not find end of transform_weight (map_weights)!")
            return 1

        # Replace the entire method
        content = content[:start_idx] + NEW_METHOD + "\n" + content[end_idx:]
        print("Replaced existing transform_weight with updated version (conv1d added).")

    with open(DEFAULT_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch applied successfully!")
    print("transform_weight now handles: shared_expert_gate (1D->2D) + conv1d (2D->3D)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
