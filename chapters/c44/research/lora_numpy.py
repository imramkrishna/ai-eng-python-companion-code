"""A LoRA linear layer from scratch in NumPy: frozen W0 plus a trainable B @ A."""

from dataclasses import dataclass, field

import numpy as np


@dataclass
class LoRALinear:
    w0: np.ndarray  # frozen pretrained weight, shape (d_out, d_in)
    r: int = 4
    alpha: float = 8.0
    seed: int = 0
    a: np.ndarray = field(init=False)
    b: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        d_out, d_in = self.w0.shape
        rng = np.random.default_rng(self.seed)
        # A starts random, B starts at zero, so the adapter begins as a no-op.
        self.a = rng.normal(0, 1 / np.sqrt(d_in), size=(self.r, d_in))
        self.b = np.zeros((d_out, self.r))

    @property
    def scale(self) -> float:
        return self.alpha / self.r

    def forward(self, x: np.ndarray) -> np.ndarray:
        """y = x W0^T + scale * (x A^T) B^T, without ever forming B @ A."""
        return x @ self.w0.T + self.scale * (x @ self.a.T) @ self.b.T

    def step(self, x: np.ndarray, y: np.ndarray, lr: float) -> float:
        """One gradient step on mean squared error; only A and B move."""
        h = x @ self.a.T  # (n, r): the low-rank bottleneck
        err = self.forward(x) - y  # (n, d_out)
        grad_out = 2 * err / err.size  # d(MSE)/d(output)
        grad_b = self.scale * grad_out.T @ h  # (d_out, r)
        grad_a = self.scale * (grad_out @ self.b).T @ x  # (r, d_in)
        self.b -= lr * grad_b
        self.a -= lr * grad_a
        return float(np.mean(err**2))

    def trainable_params(self) -> int:
        return self.a.size + self.b.size

    def merged(self) -> np.ndarray:
        """Fold the adapter into a plain weight matrix for zero-overhead serving."""
        return self.w0 + self.scale * self.b @ self.a
