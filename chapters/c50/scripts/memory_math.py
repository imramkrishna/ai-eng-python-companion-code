"""How much memory does an open-weight model need, and how fast can it decode?"""

from dataclasses import dataclass

GIB = 1024**3

# Effective bits per weight of common GGUF quantization types (averages over a
# whole model file: K-quant "M" mixes keep some tensors at higher precision).
BITS = {"Q4_K_M": 4.85, "Q5_K_M": 5.69, "Q6_K": 6.56, "Q8_0": 8.5, "F16": 16.0}
KV_BYTES = {"f16": 2.0, "q8_0": 1.0625, "q4_0": 0.5625}  # per cached element
RUNTIME_OVERHEAD_GIB = 1.0  # compute buffers, CUDA/Metal context: a rule of thumb


@dataclass(frozen=True)
class Arch:
    """The handful of config.json fields that decide size and KV cache."""

    name: str
    layers: int
    hidden: int
    intermediate: int
    heads: int
    kv_heads: int
    vocab: int
    head_dim: int = 128

    def params(self) -> int:
        q_and_o = 2 * self.hidden * self.heads * self.head_dim
        k_and_v = 2 * self.hidden * self.kv_heads * self.head_dim
        mlp = 3 * self.hidden * self.intermediate  # gate, up, down (SwiGLU)
        per_layer = q_and_o + k_and_v + mlp + 2 * self.hidden  # + two RMSNorms
        embeddings = 2 * self.vocab * self.hidden  # input table + output head
        return self.layers * per_layer + embeddings + self.hidden

    def kv_gib(self, context: int, kv_type: str = "f16") -> float:
        elements = 2 * self.layers * self.kv_heads * self.head_dim * context
        return elements * KV_BYTES[kv_type] / GIB


MODELS = [
    Arch("llama3.1:8b", 32, 4096, 14_336, 32, 8, 128_256),
    Arch("qwen2.5:7b", 28, 3584, 18_944, 28, 4, 152_064),
    Arch("qwen3:8b", 36, 4096, 12_288, 32, 8, 151_936),
    Arch("mistral:7b", 32, 4096, 14_336, 32, 8, 32_768),
    Arch("qwen2.5:14b", 48, 5120, 13_824, 40, 8, 152_064),
    Arch("llama3.3:70b", 80, 8192, 28_672, 64, 8, 128_256),
]


def weights_gib(arch: Arch, quant: str) -> float:
    return arch.params() * BITS[quant] / 8 / GIB


def total_gib(arch: Arch, quant: str, context: int, kv_type: str = "f16") -> float:
    return (
        weights_gib(arch, quant) + arch.kv_gib(context, kv_type) + RUNTIME_OVERHEAD_GIB
    )


def decode_ceiling(
    arch: Arch,
    quant: str,
    vram_gib: float,
    gpu_gbs: float,
    cpu_gbs: float,
    context: int = 8192,
) -> tuple[float, float]:
    """Share of weights on the GPU, and an upper bound on tokens per second.

    Decoding reads every weight once per token, so speed is bounded by memory
    bandwidth. Weights that do not fit in VRAM run from (slower) system RAM.
    """
    weights = weights_gib(arch, quant) * GIB
    free = vram_gib - RUNTIME_OVERHEAD_GIB - arch.kv_gib(context)  # KV cache first
    room = max(0.0, free * GIB)
    on_gpu = min(1.0, room / weights)
    seconds = weights * on_gpu / (gpu_gbs * 1e9) + weights * (1 - on_gpu) / (
        cpu_gbs * 1e9
    )
    return on_gpu, 1 / seconds


if __name__ == "__main__":
    print(f"{'model':<18}{'params':>7}" + "".join(f"{q:>8}" for q in BITS))
    for m in MODELS:
        sizes = "".join(f"{weights_gib(m, q):8.1f}" for q in BITS)
        print(f"{m.name:<18}{m.params() / 1e9:6.2f}B{sizes}")

    print("\nKV cache (GiB) at f16 / q8_0:")
    for m in MODELS[:4]:
        cells = "  ".join(
            f"{ctx // 1024:>3}k {m.kv_gib(ctx):4.1f}/{m.kv_gib(ctx, 'q8_0'):4.1f}"
            for ctx in (8192, 32_768, 131_072)
        )
        print(f"{m.name:<12} {cells}")

    print("\nQ4_K_M, 8k context: total memory and decode ceiling")
    machines = {  # VRAM GiB, GPU GB/s; system RAM is dual-channel DDR5 (~90 GB/s)
        "RTX 4060 8 GB": (8, 272),
        "RTX 4090 24 GB": (24, 1008),
        "CPU only": (0, 90),
    }
    for m in (MODELS[0], MODELS[4], MODELS[5]):
        need = total_gib(m, "Q4_K_M", 8192)
        cells = []
        for label, (vram, bw) in machines.items():
            share, tps = decode_ceiling(m, "Q4_K_M", vram, bw, cpu_gbs=90)
            cells.append(f"{label}: {share:4.0%} GPU, {tps:5.1f} tok/s")
        print(f"{m.name} needs {need:.1f} GiB")
        print("   " + "\n   ".join(cells))
