import numpy as np

# Hand-made 2-D "embeddings": axis 0 ~ "about air", axis 1 ~ "about money".
vectors = {
    "smog": np.array([0.90, 0.10]),
    "pm2.5": np.array([0.95, 0.05]),
    "haze": np.array([0.80, 0.20]),
    "invoice": np.array([0.10, 0.90]),
    "refund": np.array([0.05, 0.95]),
}


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


query = vectors["smog"]
ranked = sorted(vectors, key=lambda w: cosine(query, vectors[w]), reverse=True)
for word in ranked:
    print(f"cos(smog, {word:<8}) = {cosine(query, vectors[word]):.3f}")
