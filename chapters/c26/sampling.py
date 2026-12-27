"""Temperature, top-k and top-p (nucleus) sampling on a toy logits vector."""

import numpy as np

VOCAB = ["Moderate", "Unhealthy", "Good", "high", "Hazardous", "bad", "banana"]
LOGITS = np.array([3.1, 2.6, 1.4, 1.2, 0.3, 0.1, -2.0])  # after "AQI today is"


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - x.max())
    return e / e.sum()


def next_token_probs(
    logits: np.ndarray,
    temperature: float = 1.0,
    top_k: int | None = None,
    top_p: float | None = None,
) -> np.ndarray:
    if temperature <= 0:  # greedy: all mass on the arg-max token
        probs = np.zeros_like(logits)
        probs[np.argmax(logits)] = 1.0
        return probs
    probs = softmax(logits / temperature)
    order = np.argsort(probs)[::-1]  # most likely first
    keep = np.ones_like(probs, dtype=bool)
    if top_k is not None:
        keep[order[top_k:]] = False
    if top_p is not None:
        cumulative = np.cumsum(probs[order])
        # Smallest prefix whose mass reaches top_p (always keep the first token).
        cutoff = int(np.searchsorted(cumulative, top_p)) + 1
        keep[order[cutoff:]] = False
    probs = np.where(keep, probs, 0.0)
    return probs / probs.sum()  # renormalize the survivors


def sample(probs: np.ndarray, rng: np.random.Generator) -> str:
    return VOCAB[rng.choice(len(probs), p=probs)]


if __name__ == "__main__":
    np.set_printoptions(precision=3, suppress=True)
    for label, kwargs in [
        ("T=1.0", {}),
        ("T=0.5", {"temperature": 0.5}),
        ("T=1.5", {"temperature": 1.5}),
        ("top_k=3", {"top_k": 3}),
        ("top_p=0.9", {"top_p": 0.9}),
    ]:
        print(f"{label:<10}", next_token_probs(LOGITS, **kwargs))

    rng = np.random.default_rng(42)
    for t in (0.0, 0.7, 1.5):
        probs = next_token_probs(LOGITS, temperature=t)
        print(f"T={t}:", " ".join(sample(probs, rng) for _ in range(8)))
