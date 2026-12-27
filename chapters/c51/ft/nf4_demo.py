"""Quantize a weight matrix to 4 bits with bitsandbytes and measure the damage."""

import bitsandbytes.functional as F
import torch

torch.manual_seed(51)
w = torch.randn(1024, 1024) * 0.02  # pretrained weights are roughly normal

print(
    "NF4 code book:",
    [round(v, 2) for v in F.get_4bit_type("nf4", device="cpu").tolist()],
)
for quant_type in ("fp4", "nf4"):
    for double in (False, True):
        q, state = F.quantize_4bit(
            w, blocksize=64, quant_type=quant_type, compress_statistics=double
        )
        err = (F.dequantize_4bit(q, state) - w).pow(2).mean().sqrt()
        rel = err / w.pow(2).mean().sqrt()
        print(f"{quant_type} double_quant={double!s:<5}  relative RMS error {rel:.2%}")

# Storage per weight: 4 bits, plus one scale ("absmax") per block of 64 weights.
plain = 4 + 32 / 64  # fp32 absmax per 64 weights
double = 4 + 8 / 64 + 32 / (64 * 256)  # 8-bit absmax, fp32 scale per 256 blocks
print(f"bits per weight: {plain:.3f} plain, {double:.3f} with double quantization")
params = 8e9
for name, bits in [("bf16", 16), ("nf4", plain), ("nf4 + double", double)]:
    print(f"8B weights in {name:<12} {params * bits / 8 / 2**30:6.2f} GiB")
