"""Deterministic checks on generated answers: matching, facts and citations."""

import re
import unicodedata
from difflib import SequenceMatcher

CITATION = re.compile(r"\[(\d+)\]")
ABSTAIN_MARKERS = ("i don't know", "i do not know", "not in the documents")


def normalize(text: str) -> str:
    """Lowercase, unify dashes and spaces, drop thousands separators."""
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[‐-―]", "-", text)  # en/em dashes -> hyphen
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)  # 6,000 -> 6000
    text = re.sub(r"[^\w\s:.%/-]", " ", text)
    return re.sub(r"\s+", " ", text).strip(" .")


def exact_match(prediction: str, reference: str) -> bool:
    return normalize(prediction) == normalize(reference)


def fuzzy_ratio(prediction: str, reference: str) -> float:
    return SequenceMatcher(None, normalize(prediction), normalize(reference)).ratio()


def fact_coverage(answer: str, facts: list[str]) -> tuple[float, list[str]]:
    """Share of must-include facts present in the answer, plus the missing ones."""
    norm = normalize(answer)
    missing = [f for f in facts if normalize(f) not in norm]
    score = 1 - len(missing) / len(facts) if facts else 1.0
    return score, missing


def is_abstention(answer: str) -> bool:
    return any(marker in answer.lower() for marker in ABSTAIN_MARKERS)


def citation_report(
    answer: str, source_docs: list[str], relevant: set[str]
) -> dict[str, float | bool]:
    """Check [n] markers against the numbered sources the model was given."""
    cited = [int(n) for n in CITATION.findall(answer)]
    valid = [n for n in cited if 1 <= n <= len(source_docs)]
    on_target = [n for n in valid if source_docs[n - 1] in relevant]
    return {
        "has_citation": bool(cited),
        "all_valid": len(valid) == len(cited),
        "precision": len(on_target) / len(valid) if valid else 0.0,
    }
