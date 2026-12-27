"""Back-of-envelope memory for running an open-weight model locally."""

GIB = 1024**3
BITS_PER_PARAM = {"fp16/bf16": 16, "int8 (Q8)": 8, "4-bit (Q4)": 4.5}  # Q4 ~ 4.5 bits


def weights_gib(n_params: float, bits: float) -> float:
    return n_params * bits / 8 / GIB


def kv_cache_gib(
    tokens: int, layers: int, kv_heads: int, head_dim: int, bytes_per: int = 2
) -> float:
    # One key and one value vector per layer, per KV head, per token.
    return 2 * layers * kv_heads * head_dim * bytes_per * tokens / GIB


for n_params in (8e9, 70e9):
    row = ", ".join(
        f"{name} {weights_gib(n_params, bits):5.1f} GiB"
        for name, bits in BITS_PER_PARAM.items()
    )
    print(f"{n_params / 1e9:>3.0f}B weights: {row}")

# Shape of an 8B model like Llama 3.1 8B: 32 layers, 8 KV heads, head_dim 128.
for ctx in (8_192, 32_768, 131_072):
    gib = kv_cache_gib(ctx, layers=32, kv_heads=8, head_dim=128)
    print(f"KV cache at {ctx:>7,} tokens: {gib:5.1f} GiB")
