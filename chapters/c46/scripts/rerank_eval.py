"""Hybrid retrieval with and without a second-stage reranker, at several depths."""

import sys
import time

from bench_common import CASES, Retrievers, connect, index_corpus

from services.atlas_ai.evals.retrieval_bench import (
    Passage,
    first_relevant_ranks,
    fmt,
    per_question,
    summarize,
)
from services.atlas_ai.evals.stats import mcnemar_exact, paired_bootstrap_diff
from services.atlas_ai.rag.fusion import rrf
from services.atlas_ai.rag.rerank import CrossEncoderReranker, LLMReranker
from services.atlas_ai.rag.retrieve import RetrievedChunk

from tests.judge_fake import HeuristicJudgeChatModel

# Usage: rerank_eval.py llm [fail_every] | rerank_eval.py ce <model dir or name>
if sys.argv[1] == "ce":
    reranker = CrossEncoderReranker(sys.argv[2], max_length=160)
else:
    fail_every = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    reranker = LLMReranker(HeuristicJudgeChatModel(fail_every=fail_every))


def to_chunk(p: Passage, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        id=p.id,
        document_id=0,
        chunk_index=p.id,
        content=p.content,
        metadata={"source": p.source},
        score=score,
        similarity=None,
        vector_rank=None,
        text_rank=None,
    )


with connect() as conn:
    r = Retrievers(conn, index_corpus(conn))

    def hybrid(q: str) -> list[RetrievedChunk]:
        lists = {"bm25": r.lexical(q), "vector": r.vector(q)}
        fused = rrf({name: [i for i, _ in hits] for name, hits in lists.items()})
        return [to_chunk(r.passages[i], s) for i, s in fused]

    def with_rerank(depth: int, timings: list[float]):
        def search(q: str) -> list[Passage]:
            candidates = hybrid(q)[:depth]
            start = time.perf_counter()
            top = reranker.rerank(q, candidates, top_n=10)
            timings.append(time.perf_counter() - start)
            return [r.passages[c.id] for c in top]

        return search

    base = first_relevant_ranks(CASES, lambda q: [r.passages[c.id] for c in hybrid(q)])
    print(f"{'pipeline':<15}{'hit@1':>18}{'hit@3':>18}{'MRR':>18}{'ms/q':>6}")
    m = summarize(base, ("hit@1", "hit@3", "mrr"))
    print(
        f"{'hybrid (RRF)':<15}{fmt(m['hit@1']):>18}{fmt(m['hit@3']):>18}"
        f"{fmt(m['mrr']):>18}{'-':>6}"
    )
    gains = {}
    for depth in (5, 20, 40):
        timings: list[float] = []
        ranks = first_relevant_ranks(CASES, with_rerank(depth, timings))
        m = summarize(ranks, ("hit@1", "hit@3", "mrr"))
        ms = 1000 * sum(timings) / len(timings)
        print(
            f"{f'+ rerank @{depth}':<15}{fmt(m['hit@1']):>18}{fmt(m['hit@3']):>18}"
            f"{fmt(m['mrr']):>18}{ms:>6.0f}"
        )
        mrr_gain = paired_bootstrap_diff(
            per_question(base, "mrr"), per_question(ranks, "mrr")
        )
        fixed, broken, p = mcnemar_exact(
            per_question(base, "hit@1"), per_question(ranks, "hit@1")
        )
        gains[depth] = f"MRR gain {mrr_gain}  hit@1 +{fixed}/-{broken} p={p:.2f}"
    print("\nPaired against hybrid (95% CI; McNemar on hit@1)")
    for depth, line in gains.items():
        print(f"  @{depth:<3} {line}")
