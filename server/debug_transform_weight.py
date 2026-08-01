#!/usr/bin/env python3
"""Add debug logging to transform_weight to see what HF names are passed."""
import sys

DEFAULT_PATH = "/root/anaconda3/envs/vllm/lib/python3.11/site-packages/vllm_gguf_plugin/weights_adapter/default.py"

DEBUG_CODE = '''    def transform_weight(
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
        # DEBUG: Log all conv1d/ssm_conv1d related weights
        if "conv1d" in hf_name or "conv" in hf_name.lower():
            import sys as _sys
            print(f"DEBUG transform_weight: hf_name={hf_name!r} weight.shape={weight.shape} ndim={weight.ndim}", file=_sys.stderr, flush=True)
        if "shared_expert_gate" in hf_name and weight.ndim == 1:
            weight = weight.reshape(1, -1)
        if "conv1d.weight" in hf_name and weight.ndim == 2:
            # GGUF: [kernel_size, dim] e.g. [4, 8192]
            # Model: [dim, 1, kernel_size] e.g. [8192, 1, 4]
            weight = weight.T.unsqueeze(1)
            import sys as _sys
            print(f"DEBUG transform_weight: AFTER transform weight.shape={weight.shape}", file=_sys.stderr, flush=True)
        return weight
'''


def main():
    with open(DEFAULT_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if "DEBUG transform_weight" in content:
        print("Debug logging already present!")
        return 0

    if "def transform_weight" not in content:
        print("ERROR: transform_weight not found!")
        return 1

    # Find and replace the transform_weight method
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

    content = content[:start_idx] + DEBUG_CODE + "\n" + content[end_idx:]

    with open(DEFAULT_PATH, "w", encoding="utf-8") as f:
        f.write(content)

    print("Debug logging added to transform_weight!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
