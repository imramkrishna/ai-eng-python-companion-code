"""Grid-search BM25's k1 and b on the golden set, with a cross-validation check."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from bench_common import CASES, DOCS

from services.atlas_ai.evals.retrieval_bench import (
    first_relevant_ranks,
    load_corpus,
    per_question,
)
from services.atlas_ai.rag.bm25 import BM25Index
from services.atlas_ai.rag.chunking import fixed_size_chunks, markdown_chunks

K1S = [0.0, 0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0]
BS = [0.0, 0.25, 0.5, 0.75, 1.0]
CHUNKERS = {
    "fixed400": lambda t: fixed_size_chunks(t, 400, 50),
    "markdown": markdown_chunks,
}
chunker = sys.argv[1] if len(sys.argv) > 1 else "fixed400"
passages = load_corpus(DOCS, CHUNKERS[chunker])
texts = [p.content for p in passages]

# rr[i, j, q] = reciprocal rank of question q under (k1, b) = (K1S[i], BS[j])
rr = np.zeros((len(K1S), len(BS), len(CASES)))
for i, k1 in enumerate(K1S):
    for j, b in enumerate(BS):
        index = BM25Index(texts, k1=k1, b=b)
        search = lambda q: [passages[d] for d, _ in index.search(q, 20)]  # noqa: E731
        rr[i, j] = per_question(first_relevant_ranks(CASES, search), "mrr")

mrr = rr.mean(axis=2)
print(f"{len(passages)} {chunker} chunks; MRR by k1 (rows) and b (columns)")
print("k1 \\ b " + "".join(f"{b:>7.2f}" for b in BS))
for k1, row in zip(K1S, mrr):
    print(f"{k1:>6.1f} " + "".join(f"{v:>7.3f}" for v in row))
best = np.unravel_index(mrr.argmax(), mrr.shape)
default = (K1S.index(1.2), BS.index(0.75))
print(f"best   k1={K1S[best[0]]} b={BS[best[1]]}  MRR={mrr[best]:.3f}")
print(f"default k1=1.2 b=0.75  MRR={mrr[default]:.3f}")

# Is the "best" cell real? Tune on half the questions, score on the other half.
rng = np.random.default_rng(46)
gains = []
for _ in range(200):
    train = rng.permutation(len(CASES))[: len(CASES) // 2]
    test = np.setdiff1d(np.arange(len(CASES)), train)
    pick = np.unravel_index(rr[:, :, train].mean(axis=2).argmax(), mrr.shape)
    gains.append(rr[pick][test].mean() - rr[default][test].mean())
gains = np.array(gains)
print(
    f"held-out gain of tuned over default: mean {gains.mean():+.3f}, "
    f"worse than default in {np.mean(gains < 0):.0%} of 200 splits"
)

if len(sys.argv) > 2:  # save the heatmap for the book
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    im = ax.imshow(mrr, cmap="viridis", aspect="auto", origin="lower")
    ax.grid(False)
    ax.set_xticks(range(len(BS)), [f"{b:.2f}" for b in BS])
    ax.set_yticks(range(len(K1S)), [str(k) for k in K1S])
    ax.set_xlabel("b (length normalization)")
    ax.set_ylabel("k1 (TF saturation)")
    for (i, j), v in np.ndenumerate(mrr):
        ax.text(
            j,
            i,
            f"{v:.2f}",
            ha="center",
            va="center",
            fontsize=8,
            color="white" if v < mrr.mean() else "black",
        )
    fig.colorbar(im, ax=ax, label="MRR")
    fig.savefig(Path(sys.argv[2]), bbox_inches="tight")
