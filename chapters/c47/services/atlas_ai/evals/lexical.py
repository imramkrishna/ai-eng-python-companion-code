"""Lexical heuristics that stand in for a judge model in offline runs."""

import re

from .checks import ABSTAIN, REFUSE, normalize
from .offline_retriever import tokenize

STOP = set(
    "a an and are as at be by can do does for from has have how i if in is it its "
    "of on or per that the their there this to was what when where which who why "
    "will with you your my me we our".split()
)
NUMBER = re.compile(r"\d+(?:[.,:]\d+)*")
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
CITATION = re.compile(r"\s*\[\d+\]")


def terms(text: str) -> set[str]:
    return {t for t in tokenize(normalize(text)) if t not in STOP}


def numbers(text: str) -> set[str]:
    return set(NUMBER.findall(text))


def claims(text: str) -> list[str]:
    """Split an answer into sentence-level claims, without citation markers."""
    parts = (CITATION.sub("", s).strip() for s in SENTENCE.split(text))
    return [p for p in parts if len(terms(p)) >= 2]


def noncommittal(text: str) -> bool:
    return bool(REFUSE.search(text) or ABSTAIN.search(text))


def support(claim: str, context: str) -> str:
    """'yes' supported, 'no' contradicted (an unseen number), 'idk' unsupported."""
    if numbers(claim) - numbers(context):
        return "no"
    words = terms(claim)
    overlap = len(words & terms(context)) / max(len(words), 1)
    return "yes" if overlap >= 0.6 else "idk"


def relevance(statement: str, question: str) -> str:
    if noncommittal(statement):
        return "idk"
    return "yes" if terms(statement) & terms(question) else "no"


def coverage(reference: str, answer: str) -> float:
    ref = terms(reference)
    return len(ref & terms(answer)) / max(len(ref), 1)
