"""Exact vs HNSW vs IVFFlat on 20,000 synthetic 1536-d vectors."""

import time

import numpy as np

from services.atlas_ai.rag.store import connect

DSN = "postgresql://postgres:postgres@localhost:5432/c29"
N, DIM, K = 20_000, 1536, 10
rng = np.random.default_rng(29)


def unit(x: np.ndarray) -> np.ndarray:
    return (x / np.linalg.norm(x, axis=-1, keepdims=True)).astype(np.float32)


# Clustered data looks more like real embeddings than uniform noise.
centers = rng.normal(size=(200, DIM))
data = unit(centers[rng.integers(0, 200, N)] + 3.2 * rng.normal(size=(N, DIM)))
queries = unit(centers[rng.integers(0, 200, 50)] + 3.2 * rng.normal(size=(50, DIM)))
truth = [set(np.argsort(-(data @ q))[:K] + 1) for q in queries]  # ids start at 1

QUERY = f"SELECT id FROM bench ORDER BY embedding <=> %s LIMIT {K}"


def measure(conn, label: str) -> None:
    start = time.perf_counter()
    found = [{r[0] for r in conn.execute(QUERY, (q,)).fetchall()} for q in queries]
    ms = (time.perf_counter() - start) * 1000 / len(queries)
    recall = np.mean([len(f & t) / K for f, t in zip(found, truth)])
    print(f"{label:<28}{ms:>8.1f} ms{recall:>10.2f}")


def build(conn, method: str, options: str) -> None:
    start = time.perf_counter()
    conn.execute(
        f"CREATE INDEX bench_{method} ON bench "
        f"USING {method} (embedding vector_cosine_ops) {options}"
    )
    print(f"{method + ' build':<28}{time.perf_counter() - start:>8.1f} s")


with connect(DSN) as conn:
    conn.autocommit = True
    conn.execute("DROP TABLE IF EXISTS bench")
    conn.execute(f"CREATE TABLE bench (id int PRIMARY KEY, embedding vector({DIM}))")
    with conn.cursor().copy("COPY bench (id, embedding) FROM STDIN") as copy:
        for i, vec in enumerate(data, 1):
            copy.write_row((i, "[" + ",".join(f"{x:.6f}" for x in vec) + "]"))
    conn.execute("ANALYZE bench")
    print(f"{'method':<28}{'latency':>11}{'recall@10':>10}")
    measure(conn, "exact (no index)")

    conn.execute("SET maintenance_work_mem = '512MB'")  # faster builds
    build(conn, "ivfflat", "WITH (lists = 100)")
    for probes in (1, 10):
        conn.execute(f"SET ivfflat.probes = {probes}")
        measure(conn, f"ivfflat probes={probes}")
    conn.execute("DROP INDEX bench_ivfflat")

    build(conn, "hnsw", "WITH (m = 16, ef_construction = 64)")
    for ef in (10, 40, 100):
        conn.execute(f"SET hnsw.ef_search = {ef}")
        measure(conn, f"hnsw ef_search={ef}")
