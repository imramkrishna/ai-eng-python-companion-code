"""Does chunk size change whether the answer-bearing text reaches the model?"""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from bm25 import BM25Retriever, Chunk

DATA = Path(__file__).resolve().parents[1] / "data"
SIZES = [25, 50, 100, 200, 400]  # words per chunk
BUDGET = 400  # words of context we are willing to pay for
SEED = 44


def window_chunks(docs_dir: Path, size: int) -> list[Chunk]:
    """Fixed-size word windows, no overlap; the doc title prefixes each chunk."""
    chunks = []
    for path in sorted(docs_dir.glob("*.md")):
        raw = path.read_text("utf-8")
        title = raw.splitlines()[0].lstrip("# ").strip()
        words = raw.split()
        for i, start in enumerate(range(0, len(words), size)):
            body = " ".join(words[start : start + size])
            chunks.append(Chunk(path.name, i, title, f"{title}\n{body}"))
    return chunks


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).lower()


def evidence_hit(texts: list[str], facts: list[str]) -> float:
    """1.0 if every required fact appears verbatim somewhere in the context."""
    context = norm(" ".join(texts))
    return float(all(norm(f) in context for f in facts))


def tfidf_search(chunks: list[Chunk]):
    vec = TfidfVectorizer(sublinear_tf=True)
    matrix = vec.fit_transform(c.text for c in chunks)

    def search(query: str, k: int) -> list[Chunk]:
        scores = (matrix @ vec.transform([query]).T).toarray().ravel()
        return [chunks[i] for i in np.argsort(-scores, kind="stable")[:k]]

    return search


def bm25_search(chunks: list[Chunk]):
    retriever = BM25Retriever(chunks)
    return lambda query, k: [c for c, _ in retriever.search(query, k=k)]


def bootstrap(scores: np.ndarray, n_boot: int = 10_000) -> tuple[float, float]:
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(scores), size=(n_boot, len(scores)))
    return tuple(np.quantile(scores[idx].mean(axis=1), [0.025, 0.975]))


def run() -> pd.DataFrame:
    golden = [json.loads(line) for line in open(DATA / "eval/atlas_golden.jsonl")]
    golden = [g for g in golden if g["must_include"]]  # skip unanswerable ones
    rows = []
    for size in SIZES:
        chunks = window_chunks(DATA / "docs", size)
        for name, make in [("bm25", bm25_search), ("tfidf", tfidf_search)]:
            search = make(chunks)
            for setting, k in [("k=3", 3), ("budget", max(1, BUDGET // size))]:
                for g in golden:
                    hits = search(g["question"], k)
                    rows.append(
                        {
                            "size": size,
                            "retriever": name,
                            "setting": setting,
                            "k": k,
                            "qid": g["id"],
                            "hit": evidence_hit(
                                [c.text for c in hits], g["must_include"]
                            ),
                        }
                    )
    return pd.DataFrame(rows)


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (setting, name, size), grp in df.groupby(["setting", "retriever", "size"]):
        scores = grp.sort_values("qid")["hit"].to_numpy()
        low, high = bootstrap(scores)
        out.append(
            {
                "setting": setting,
                "retriever": name,
                "size": size,
                "k": grp["k"].iloc[0],
                "hit_rate": scores.mean(),
                "ci_low": low,
                "ci_high": high,
            }
        )
    return pd.DataFrame(out)


if __name__ == "__main__":
    df = run()
    df.to_csv("chunk_runs.csv", index=False)
    pd.set_option("display.width", 88)
    print(summarize(df).round(3).to_string(index=False))
