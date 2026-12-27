"""A deterministic stand-in for rag.answer: extractive, offline, imperfect."""

import re

from .offline_retriever import BM25Retriever, tokenize

SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")


def extractive_answer(
    retriever: BM25Retriever, question: str, k: int = 3, min_score: float = 9.0
) -> tuple[str, list[str]]:
    """Return (answer with [n] citations, doc of each numbered source)."""
    hits = retriever.search(question, k=k)
    sources = [chunk.doc for chunk, _ in hits]
    if not hits or hits[0][1] < min_score:  # weak evidence: abstain
        return "I don't know based on the Pulse Labs documents.", sources
    q_terms = set(tokenize(question))
    candidates = []
    for n, (chunk, _) in enumerate(hits, start=1):
        for sentence in SENTENCE.split(chunk.text):
            overlap = len(q_terms & set(tokenize(sentence)))
            if overlap and not sentence.startswith(("#", "|", "*Owner")):
                clean = sentence.replace("**", "").strip(" -")
                candidates.append((overlap, -n, clean, n))
    candidates.sort(reverse=True)
    picked = candidates[:2]
    return " ".join(f"{s} [{n}]" for _, _, s, n in picked), sources
