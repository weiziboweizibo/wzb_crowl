#!/usr/bin/env python3
"""
Patch v2 for vllm-gguf-plugin's default.py

Fix: conv1d weight shape mismatch (2D vs 3D) - CORRECTED version.

Problem:
  The GGUF tensor 'ssm_conv1d.weight' is stored as 2D [4, 8192] but the
  gguf-py reader returns it as [8192, 4] (already transposed to [conv_dim, kernel]).
  The model parameter 'model.layers.X.linear_attn.conv1d.weight' is 3D
  [conv_dim, 1, kernel] (e.g. [8192, 1, 4] full, sharded to [2048, 1, 4]).

  The mamba_v2_sharded_weight_loader slices the loaded weight on dim 0:
    loaded_weight[0:2048] -> [2048, 4]  (2D)
  and tries to assign to param.data[0:2048, ...] -> [2048, 1, 4]  (3D)
  which fails because [2048, 4] cannot broadcast to [2048, 1, 4].

Fix:
  In transform_weight, unsqueeze the conv1d weight from [conv_dim, kernel]
  to [conv_dim, 1, kernel] so the sharded loader slices correctly to
  [shard, 1, kernel].

  DO NOT transpose - the weight already arrives as [conv_dim, kernel].
"""
import sys

DEFAULT_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/weights_adapter/default.py"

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

        Reshape conv1d weight from 2D [conv_dim, kernel] to 3D
        [conv_dim, 1, kernel]. The gguf-py reader returns ssm_conv1d
        as [conv_dim, kernel] (already transposed from GGUF's [kernel,
        conv_dim]). The model's conv1d.weight is 3D because of
        conv1d.weight.data.unsqueeze(1) in QwenGatedDeltaNetAttention.
        """
        if "shared_expert_gate" in hf_name and weight.ndim == 1:
            weight = weight.reshape(1, -1)
        if "conv1d.weight" in hf_name and weight.ndim == 2:
            # gguf-py returns [conv_dim, kernel], model expects [conv_dim, 1, kernel]
            weight = weight.unsqueeze(1)
        return weight
'''


def main():
    with open(DEFAULT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if "def transform_weight" not in content:
        print("ERROR: transform_weight not found!")
        return 1

    # Find and replace the entire transform_weight method
    start_marker = "    def transform_weight("
    end_marker = "    def map_weights("

    start_idx = content.find(start_marker)
    if start_idx == -1:
        print("ERROR: Could not find start of transform_weight!")
        return 1

    end_idx = content.find(end_marker, start_idx)
    if end_idx == -1:
        print("ERROR: Could not find end of transform_weight!")
        return 1

    content = content[:start_idx] + NEW_METHOD + "\n" + content[end_idx:]

    with open(DEFAULT_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Patch v2 applied successfully!")
    print("transform_weight now: shared_expert_gate (1D->2D) + conv1d (2D->3D, NO transpose)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
