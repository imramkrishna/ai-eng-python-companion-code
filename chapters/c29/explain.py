import numpy as np

from services.atlas_ai.rag.store import connect

conn = connect("postgresql://postgres:postgres@localhost:5432/c29")
q = np.random.default_rng(1).normal(size=1536).astype(np.float32)
for sql in (
    "SELECT id FROM bench ORDER BY embedding <=> %s LIMIT 10",
    "SELECT id FROM bench ORDER BY embedding <-> %s LIMIT 10",
):
    plan = conn.execute("EXPLAIN (ANALYZE, COSTS OFF) " + sql, (q,)).fetchall()
    print("\n".join(row[0] for row in plan), end="\n\n")
