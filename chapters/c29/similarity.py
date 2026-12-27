"""Cosine, dot product and Euclidean distance on toy 3-d 'embeddings'."""

import numpy as np

# Pretend dimensions: [air quality, weather, HR/people]
vectors = {
    "PM2.5 spiked in Kathmandu": np.array([0.9, 0.3, 0.0]),
    "Smog warning for the valley": np.array([0.8, 0.4, 0.1]),
    "Heavy monsoon rain expected": np.array([0.1, 0.9, 0.0]),
    "Annual leave carries over": np.array([0.0, 0.0, 1.0]),
}
query = np.array([1.8, 0.6, 0.0])  # same direction as the first, twice as long


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


print(f"{'sentence':<30}{'cosine':>8}{'dot':>7}{'L2':>7}")
for text, v in vectors.items():
    l2 = np.linalg.norm(query - v)
    print(f"{text:<30}{cosine(query, v):>8.3f}{query @ v:>7.3f}{l2:>7.3f}")
