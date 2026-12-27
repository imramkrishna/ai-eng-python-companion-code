"""Adapt a frozen 'pretrained' layer to a new task whose change is truly rank 4."""

import numpy as np

from lora_numpy import LoRALinear

rng = np.random.default_rng(44)
d_in, d_out, n = 128, 128, 1024

w0 = rng.normal(0, 1 / np.sqrt(d_in), size=(d_out, d_in))  # "pretrained"
u = rng.normal(size=(d_out, 4))
v = rng.normal(size=(4, d_in))
delta_true = 0.5 * u @ v / np.sqrt(d_in)  # the task-specific change: rank 4
x = rng.normal(size=(n, d_in))
y = x @ (w0 + delta_true).T + rng.normal(0, 0.05, size=(n, d_out))

base_mse = float(np.mean((x @ w0.T - y) ** 2))
print(f"full fine-tune would train {w0.size:,} params; base MSE {base_mse:.3f}")

curves: dict[int, list[float]] = {}
for r in [1, 2, 4, 8, 16]:
    layer = LoRALinear(w0.copy(), r=r, alpha=2 * r, seed=r)
    curves[r] = [layer.step(x, y, lr=1.0) for _ in range(300)]
    share = layer.trainable_params() / w0.size
    print(
        f"r={r:>2}  trainable={layer.trainable_params():>6,} ({share:6.2%})"
        f"  final MSE={curves[r][-1]:.4f}"
    )
    if r == 4:
        merged_out = x @ layer.merged().T
        gap = np.max(np.abs(merged_out - layer.forward(x)))
        print(f"      merged vs adapter max |diff| = {gap:.1e}")
        assert np.allclose(layer.w0, w0)  # the base weights never moved

np.save("lora_curves.npy", np.array([curves[r] for r in [1, 2, 4, 8, 16]]))
