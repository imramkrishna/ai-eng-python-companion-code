"""Sweep the BM25 weight in weighted fusion; compare normalizations with RRF."""

import sys

import matplotlib.pyplot as plt
import numpy as np
from bench_common import CASES, Retrievers, connect, index_corpus

from services.atlas_ai.evals.retrieval_bench import first_relevant_ranks, per_question
from services.atlas_ai.rag.fusion import rrf, weighted_fusion

WEIGHTS = np.round(np.linspace(0, 1, 11), 1)
with connect() as conn:
    r = Retrievers(conn, index_corpus(conn))
    cache = {c.question: (r.lexical(c.question), r.vector(c.question)) for c in CASES}

    def mrr(search) -> float:
        return per_question(first_relevant_ranks(CASES, search), "mrr").mean()

    curves = {}
    for norm in ("none", "minmax", "zscore"):
        curves[norm] = [
            mrr(
                lambda q, w=w: r.as_passages(
                    weighted_fusion(
                        {"bm25": cache[q][0], "vector": cache[q][1]},
                        {"bm25": w, "vector": 1 - w},
                        norm=norm,
                    )[:20]
                )
            )
            for w in WEIGHTS
        ]
    rrf_curve = [
        mrr(
            lambda q, w=w: r.as_passages(
                rrf(
                    {
                        "bm25": [i for i, _ in cache[q][0]],
                        "vector": [i for i, _ in cache[q][1]],
                    },
                    weights={"bm25": w, "vector": 1 - w},
                )[:20]
            )
        )
        for w in WEIGHTS
    ]

print("w_bm25 " + "".join(f"{w:>6.1f}" for w in WEIGHTS))
for name, ys in [*curves.items(), ("rrf", rrf_curve)]:
    print(f"{name:<7}" + "".join(f"{y:>6.2f}" for y in ys))

if len(sys.argv) > 1:
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    for name, ys in [*curves.items(), ("weighted RRF", rrf_curve)]:
        ax.plot(WEIGHTS, ys, marker="o", ms=3, label=name)
    ax.set_xlabel("weight on BM25 (vector gets 1 - w)")
    ax.set_ylabel("MRR (27 questions)")
    ax.legend()
    fig.savefig(sys.argv[1], bbox_inches="tight")
