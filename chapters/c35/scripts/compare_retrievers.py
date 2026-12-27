"""Compare retriever v1 (top-3 chunks) with v2 (top-3, one chunk per document)."""

from pathlib import Path

from services.atlas_ai.evals.golden import load_golden
from services.atlas_ai.evals.offline_retriever import BM25Retriever
from services.atlas_ai.evals.run_retrieval import evaluate_retrieval
from services.atlas_ai.evals.stats import (
    bootstrap_ci,
    mcnemar_exact,
    paired_bootstrap_diff,
)

data = Path("data")
golden = load_golden(data / "eval/atlas_golden.jsonl", data / "docs")
retriever = BM25Retriever.from_dir(data / "docs")


def v1(q: str) -> list[str]:
    return [c.doc for c, _ in retriever.search(q, k=3)]


def v2(q: str) -> list[str]:
    return [c.doc for c, _ in retriever.search_diverse(q, k=3, max_per_doc=1)]


a, b = evaluate_retrieval(golden, v1), evaluate_retrieval(golden, v2)
for metric in ["recall_at_3", "ndcg_at_3"]:
    print(f"{metric:12} v1 {bootstrap_ci(a[metric])}")
    print(f"{'':12} v2 {bootstrap_ci(b[metric])}")
    print(f"{'':12} Δ  {paired_bootstrap_diff(a[metric], b[metric])}")

fixed, broken, p = mcnemar_exact(a["recall_at_3"] == 1, b["recall_at_3"] == 1)
print(f"full recall: fixed by v2={fixed}, broken by v2={broken}, McNemar p={p:.3f}")
