import numpy as np

from attention import attention, causal_mask

rng = np.random.default_rng(0)
n, d_model, n_heads = 6, 16, 4
d_head = d_model // n_heads
x = rng.normal(size=(n, d_model))
w_qkv = rng.normal(scale=d_model**-0.5, size=(d_model, 3 * d_model))
w_out = rng.normal(scale=d_model**-0.5, size=(d_model, d_model))

q, k, v = np.split(x @ w_qkv, 3, axis=-1)  # each (6, 16)


def split_heads(t: np.ndarray) -> np.ndarray:
    return t.reshape(n, n_heads, d_head).transpose(1, 0, 2)  # (4, 6, 4)


out, weights = attention(*map(split_heads, (q, k, v)), mask=causal_mask(n))
merged = out.transpose(1, 0, 2).reshape(n, d_model) @ w_out  # back to (6, 16)
print("per-head weights:", weights.shape, "-> layer output:", merged.shape)
