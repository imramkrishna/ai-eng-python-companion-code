"""Score a retriever against the golden set and print a report."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

from .golden import GoldenExample, load_golden
from .metrics import hit_at_k, ndcg_at_k, recall_at_k, reciprocal_rank
from .offline_retriever import BM25Retriever

# Any retriever works if it maps a question to a ranked list of document ids.
SearchFn = Callable[[str], list[str]]


def evaluate_retrieval(
    examples: list[GoldenExample], search: SearchFn, k: int = 3
) -> pd.DataFrame:
    rows = []
    for ex in examples:
        if not ex.relevant_docs:  # unanswerable: nothing to retrieve
            continue
        ranked = search(ex.question)  # one doc id per retrieved chunk
        rel = ex.relevant_docs
        rows.append(
            {
                "id": ex.id,
                "type": ex.type,
                "hit_at_1": hit_at_k(ranked, rel, 1),
                "hit_at_3": hit_at_k(ranked, rel, k),
                "recall_at_3": recall_at_k(ranked, rel, k),
                "mrr": reciprocal_rank(ranked, rel),
                "ndcg_at_3": ndcg_at_k(ranked, rel, k),
                "top_docs": ", ".join(d.removesuffix(".md")[:12] for d in ranked[:3]),
            }
        )
    return pd.DataFrame(rows)


def bm25_search(retriever: BM25Retriever, k: int = 3) -> SearchFn:
    return lambda q: [chunk.doc for chunk, _ in retriever.search(q, k=k)]


if __name__ == "__main__":
    pd.set_option("display.width", 88)
    data = Path("data")
    golden = load_golden(data / "eval/atlas_golden.jsonl", data / "docs")
    retriever = BM25Retriever.from_dir(data / "docs")
    scores = evaluate_retrieval(golden, bm25_search(retriever))
    metrics = ["hit_at_1", "hit_at_3", "recall_at_3", "mrr", "ndcg_at_3"]
    print(scores[metrics].mean().round(3).to_string())
    print()
    print(scores.groupby("type")[metrics].mean().round(3))
    print()
    misses = scores[scores["recall_at_3"] < 1]
    print(
        misses[["id", "type", "recall_at_3", "mrr", "top_docs"]].to_string(index=False)
    )
