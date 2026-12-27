"""BM25 from first principles: IDF times a saturated, length-normalized TF."""

import math
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

# Keep identifiers whole: pm2.5, pm2_5, wind_speed_10m, 11:00, ops@pulselabs.np
TOKEN = re.compile(r"[a-z0-9_]+(?:[.:@][a-z0-9_]+)*")
Analyzer = Callable[[str], list[str]]
# A deliberately short list: scikit-learn's 318 words include "call", "fire"
# and "system", which are content words in an on-call runbook.
STOP_WORDS = frozenset(
    "a an and are as at be by can do does for from has have how i if in is it its"
    " me my of on or our should so than that the their them then there these they"
    " this to was we what when where which who why will with you your".split()
)


def analyze(text: str) -> list[str]:
    """Lowercase, tokenize, drop stop words, strip plural endings."""
    out = []
    for token in TOKEN.findall(text.lower()):
        if token in STOP_WORDS:
            continue
        if len(token) > 4 and token.endswith("ies"):
            token = token[:-3] + "y"  # policies -> policy
        elif len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
            token = token[:-1]  # alerts -> alert, but not access -> acces
        out.append(token)
    return out


@dataclass(frozen=True)
class TermScore:
    term: str
    tf: int
    idf: float
    score: float


class BM25Index:
    """An in-memory inverted index scored with Okapi BM25 (Lucene's IDF)."""

    def __init__(
        self,
        texts: Sequence[str],
        k1: float = 1.2,
        b: float = 0.75,
        analyzer: Analyzer = analyze,
    ) -> None:
        if k1 < 0 or not 0 <= b <= 1:
            raise ValueError("need k1 >= 0 and 0 <= b <= 1")
        self.k1, self.b, self.analyzer = k1, b, analyzer
        self.tfs = [Counter(analyzer(t)) for t in texts]
        self.lengths = np.array([sum(tf.values()) for tf in self.tfs], dtype=float)
        self.avgdl = float(self.lengths.mean()) if len(texts) else 0.0
        # The inverted index: term -> [(doc number, term frequency), ...]
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for doc, tf in enumerate(self.tfs):
            for term, count in tf.items():
                self.postings[term].append((doc, count))

    def __len__(self) -> int:
        return len(self.tfs)

    def idf(self, term: str) -> float:
        """Rare terms weigh more. The +1 keeps IDF positive for common terms."""
        n, df = len(self), len(self.postings.get(term, ()))
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def tf_weight(self, tf: float, length: float) -> float:
        """Saturating TF: approaches k1 + 1 as tf grows; longer docs saturate later."""
        norm = self.k1 * (1 - self.b + self.b * length / self.avgdl)
        return tf * (self.k1 + 1) / (tf + norm)

    def scores(self, query: str) -> np.ndarray:
        """BM25 score of every document; touches only the query terms' postings."""
        out = np.zeros(len(self))
        for term in set(self.analyzer(query)):  # each query term counts once
            idf = self.idf(term)
            for doc, tf in self.postings.get(term, ()):
                out[doc] += idf * self.tf_weight(tf, self.lengths[doc])
        return out

    def search(self, query: str, k: int = 10) -> list[tuple[int, float]]:
        """Top-k (doc number, score) pairs; documents with no query term are dropped."""
        scores = self.scores(query)
        top = np.argsort(-scores, kind="stable")[:k]
        return [(int(i), float(scores[i])) for i in top if scores[i] > 0]

    def explain(self, query: str, doc: int) -> list[TermScore]:
        """Per-term contributions to one document's score, largest first."""
        parts = []
        for term in sorted(set(self.analyzer(query))):
            tf = self.tfs[doc].get(term, 0)
            idf = self.idf(term)
            score = idf * self.tf_weight(tf, self.lengths[doc]) if tf else 0.0
            parts.append(TermScore(term, tf, round(idf, 3), round(float(score), 3)))
        return sorted(parts, key=lambda p: -p.score)
