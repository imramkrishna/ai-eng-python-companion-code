"""Three lexical rankers on the golden set: our BM25, rank_bm25, Postgres FTS."""

from bench_common import CASES, Retrievers, connect, index_corpus
from rank_bm25 import BM25Okapi

from services.atlas_ai.evals.retrieval_bench import first_relevant_ranks, fmt, summarize
from services.atlas_ai.rag.bm25 import analyze

PG_SQL = """
SELECT id FROM chunks, (
    SELECT replace(websearch_to_tsquery('english', %(q)s)::text, ' & ', ' | ')
           ::tsquery AS tsq
) q
WHERE owner_id = 1 AND tsv @@ tsq
ORDER BY {fn}(tsv, tsq, %(norm)s) DESC, id LIMIT 20
"""

with connect() as conn:
    passages = index_corpus(conn)
    ours = Retrievers(conn, passages)
    okapi = BM25Okapi([analyze(p.content) for p in passages], k1=1.2, b=0.75)

    def rank_bm25_search(q: str):
        scores = okapi.get_scores(analyze(q))
        order = sorted(range(len(scores)), key=lambda i: -scores[i])[:20]
        return [passages[i] for i in order if scores[i] > 0]

    def pg_search(fn: str, norm: int):
        def search(q: str):
            rows = conn.execute(PG_SQL.format(fn=fn), {"q": q, "norm": norm})
            return [passages[i] for (i,) in rows.fetchall()]

        return search

    runs = {
        "BM25 (ours)": lambda q: ours.as_passages(ours.lexical(q, 20)),
        "rank_bm25 Okapi": rank_bm25_search,
        "ts_rank": pg_search("ts_rank", 0),
        "ts_rank norm=1": pg_search("ts_rank", 1),
        "ts_rank_cd": pg_search("ts_rank_cd", 0),
        "ts_rank_cd norm=1": pg_search("ts_rank_cd", 1),
    }
    print(f"{len(CASES)} questions, {len(passages)} markdown chunks")
    print(f"{'ranker':<19}{'hit@1':>18}{'hit@5':>18}{'MRR':>18}")
    for name, search in runs.items():
        m = summarize(first_relevant_ranks(CASES, search))
        print(
            f"{name:<19}{fmt(m['hit@1']):>18}{fmt(m['hit@5']):>18}{fmt(m['mrr']):>18}"
        )
