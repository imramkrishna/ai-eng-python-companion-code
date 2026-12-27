"""End-to-end answer eval: facts, abstention and citations per question."""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

from .fake_atlas import extractive_answer
from .generation import citation_report, fact_coverage, is_abstention
from .golden import GoldenExample, load_golden
from .offline_retriever import BM25Retriever

# question -> (answer text with [n] markers, document of each numbered source)
AnswerFn = Callable[[str], tuple[str, list[str]]]


def evaluate_answers(examples: list[GoldenExample], answer: AnswerFn) -> pd.DataFrame:
    rows = []
    for ex in examples:
        text, sources = answer(ex.question)
        abstained = is_abstention(text)
        should_abstain = ex.type == "unanswerable"
        cites = citation_report(text, sources, ex.relevant_docs)
        coverage, missing = fact_coverage(text, ex.must_include)
        rows.append(
            {
                "id": ex.id,
                "type": ex.type,
                "abstain_ok": abstained == should_abstain,
                "facts": None if should_abstain else coverage,
                "cites_valid": cites["all_valid"],
                "cite_precision": None if should_abstain else cites["precision"],
                "missing": "; ".join(missing)[:30],
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    pd.set_option("display.width", 88)
    data = Path("data")
    golden = load_golden(data / "eval/atlas_golden.jsonl", data / "docs")
    retriever = BM25Retriever.from_dir(data / "docs")
    df = evaluate_answers(golden, lambda q: extractive_answer(retriever, q))
    cols = ["abstain_ok", "facts", "cites_valid", "cite_precision"]
    print(df.groupby("type")[cols].mean().round(2))
    print()
    print(df[~df["abstain_ok"]][["id", "type", "missing"]].to_string(index=False))
