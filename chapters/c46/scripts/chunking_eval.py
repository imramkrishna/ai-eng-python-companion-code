"""Document-aware vs semantic chunking, head to head, on three retrievers."""

import statistics

from bench_common import CASES, EMBEDDINGS, Retrievers, connect, index_corpus

from services.atlas_ai.evals.retrieval_bench import (
    first_relevant_ranks,
    fmt,
    per_question,
    summarize,
)
from services.atlas_ai.evals.stats import paired_bootstrap_diff
from services.atlas_ai.rag.chunking import (
    fixed_size_chunks,
    markdown_chunks,
    semantic_chunks,
)
from services.atlas_ai.rag.fusion import rrf

CHUNKERS = {
    "fixed-800": lambda t: fixed_size_chunks(t, 800, 100),
    "markdown": markdown_chunks,
    "semantic": lambda t: semantic_chunks(t, EMBEDDINGS, percentile=20),
    "semantic-w2": lambda t: semantic_chunks(
        t, EMBEDDINGS, percentile=20, window=2, min_size=200
    ),
}
reciprocal = {}  # (chunker, retriever) -> per-question reciprocal ranks
with connect() as conn:
    print(
        f"{'chunker':<13}{'n':>4}{'chars':>6}  {'retriever':<7}{'hit@1':>18}{'MRR':>18}"
    )
    for name, chunker in CHUNKERS.items():
        passages = index_corpus(conn, chunker)
        r = Retrievers(conn, passages)
        mean_chars = statistics.mean(len(p.content) for p in passages)
        searches = {
            "bm25": lambda q: r.as_passages(r.lexical(q, 20)),
            "vector": lambda q: r.as_passages(r.vector(q, 20)),
            "rrf": lambda q: r.as_passages(
                rrf(
                    {
                        "b": [i for i, _ in r.lexical(q)],
                        "v": [i for i, _ in r.vector(q)],
                    }
                )
            ),
        }
        for retriever, search in searches.items():
            ranks = first_relevant_ranks(CASES, search)
            m = summarize(ranks, ("hit@1", "mrr"))
            reciprocal[name, retriever] = per_question(ranks, "mrr")
            label = f"{name:<13}{len(passages):>4}{mean_chars:>6.0f}  "
            if retriever != "bm25":
                label = " " * len(label)
            print(f"{label}{retriever:<7}{fmt(m['hit@1']):>18}{fmt(m['mrr']):>18}")

print("\nPaired MRR difference, markdown minus semantic-w2 (95% bootstrap CI)")
for retriever in ("bm25", "vector", "rrf"):
    diff = paired_bootstrap_diff(
        reciprocal["semantic-w2", retriever], reciprocal["markdown", retriever]
    )
    print(f"  {retriever:<7}{diff}")
