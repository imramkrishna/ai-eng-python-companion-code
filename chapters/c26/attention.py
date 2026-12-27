"""Scaled dot-product attention with a causal mask, in plain NumPy."""

import numpy as np


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    x = x - x.max(axis=axis, keepdims=True)  # stability: exp never overflows
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)


def causal_mask(n: int) -> np.ndarray:
    # True above the diagonal: position i may not look at positions j > i.
    return np.triu(np.ones((n, n), dtype=bool), k=1)


def attention(
    q: np.ndarray, k: np.ndarray, v: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    d_k = q.shape[-1]
    scores = q @ k.swapaxes(-2, -1) / np.sqrt(d_k)  # (..., n, n)
    if mask is not None:
        scores = np.where(mask, -np.inf, scores)
    weights = softmax(scores, axis=-1)
    return weights @ v, weights


if __name__ == "__main__":
    rng = np.random.default_rng(26)
    tokens = ["PM2.5", " in", " Kathmandu", " was", " very", " high"]
    n, vocab_size, d_model, d_head = len(tokens), 1000, 16, 8

    token_ids = np.array([412, 87, 903, 120, 655, 371])  # from a tokenizer
    embedding_table = rng.normal(size=(vocab_size, d_model))
    x = embedding_table[token_ids]  # lookup: one row per token -> (6, 16)

    # Learned in a real model; random here, scaled the way training starts them.
    w_q, w_k, w_v = (
        rng.normal(scale=d_model**-0.5, size=(d_model, d_head)) for _ in range(3)
    )
    q, k, v = x @ w_q, x @ w_k, x @ w_v
    out, weights = attention(q, k, v, mask=causal_mask(n))

    print("x:", x.shape, " q/k/v:", q.shape, " weights:", weights.shape)
    print("out:", out.shape)
    np.set_printoptions(precision=2, suppress=True)
    print(weights)
    print("row sums:", weights.sum(axis=-1))
