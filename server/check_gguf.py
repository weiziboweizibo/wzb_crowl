"""Check GGUF metadata to determine the base model for tokenizer selection."""
import sys

try:
    from gguf import GGUFReader
except ImportError:
    print("gguf package not available, trying alternative method...")
    sys.exit(1)

gguf_path = sys.argv[1] if len(sys.argv) > 1 else "/root/models/qwen3.6/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf"
reader = GGUFReader(gguf_path)

fields_to_check = [
    "general.name",
    "general.architecture",
    "tokenizer.ggml.model",
    "qwen3.block_count",
    "qwen3.context_length",
    "qwen3.embedding_length",
    "qwen3.attention.head_count",
    "qwen3.attention.head_count_kv",
    "qwen3.feed_forward_length",
    "qwen3.attention.layer_norm_rms_epsilon",
]

for field_name in fields_to_check:
    field = reader.get_field(field_name)
    if field is not None:
        # Read the raw values
        try:
            if len(field.types) > 0 and field.types[0] == 8:  # STRING
                val = bytes(field.parts[field.data[0]]).decode('utf-8', errors='replace')
            else:
                val = list(field.parts[field.data[0]:field.data[-1]+1]) if field.data else None
        except Exception:
            val = str(field.types)
        print(f"{field_name}: {val}")
    else:
        print(f"{field_name}: not found")

# Also list all fields
print("\n=== All fields ===")
for field_name in reader.fields:
    print(f"  {field_name}")
