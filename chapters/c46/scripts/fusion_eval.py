"""BM25, vectors, RRF and weighted fusion (three normalizations) on the golden set."""

from bench_common import CASES, Retrievers, connect, index_corpus

from services.atlas_ai.evals.retrieval_bench import first_relevant_ranks, fmt, summarize
from services.atlas_ai.rag.fusion import rrf, weighted_fusion

with connect() as conn:
    r = Retrievers(conn, index_corpus(conn))

    def hybrid_rrf(q: str, weights=None):
        lists = {"bm25": r.lexical(q), "vector": r.vector(q)}
        ranked = {name: [i for i, _ in hits] for name, hits in lists.items()}
        return r.as_passages(rrf(ranked, weights=weights)[:20])

    def hybrid_weighted(q: str, norm, w_bm25: float = 0.5):
        lists = {"bm25": r.lexical(q), "vector": r.vector(q)}
        weights = {"bm25": w_bm25, "vector": 1 - w_bm25}
        return r.as_passages(weighted_fusion(lists, weights, norm=norm)[:20])

    runs = {
        "BM25 only": lambda q: r.as_passages(r.lexical(q, 20)),
        "vector only": lambda q: r.as_passages(r.vector(q, 20)),
        "RRF k=60": hybrid_rrf,
        "RRF 0.7/0.3": lambda q: hybrid_rrf(q, {"bm25": 0.7, "vector": 0.3}),
        "weighted raw": lambda q: hybrid_weighted(q, "none"),
        "weighted minmax": lambda q: hybrid_weighted(q, "minmax"),
        "weighted z-score": lambda q: hybrid_weighted(q, "zscore"),
    }
    print(f"{'retriever':<18}{'hit@1':>18}{'hit@5':>18}{'MRR':>18}")
    for name, search in runs.items():
        m = summarize(first_relevant_ranks(CASES, search))
        print(
            f"{name:<18}{fmt(m['hit@1']):>18}{fmt(m['hit@5']):>18}{fmt(m['mrr']):>18}"
        )
