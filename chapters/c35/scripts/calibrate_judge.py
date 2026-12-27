"""Compare judge verdicts with human labels on the calibration set."""

import json
from pathlib import Path

import pandas as pd
from langchain_core.runnables import Runnable
from sklearn.metrics import cohen_kappa_score, confusion_matrix

from services.atlas_ai.evals.fakes import fake_judge
from services.atlas_ai.evals.judge import judge_groundedness

LABELS = ["grounded", "partial", "ungrounded"]


def calibrate(judge: Runnable, path: Path) -> pd.DataFrame:
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    for row in rows:
        verdict = judge_groundedness(
            judge, row["question"], row["context"], row["answer"]
        )
        row["judge_label"] = verdict.label
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = calibrate(fake_judge(), Path("data/eval/judge_calibration.jsonl"))
    human, judge = df["human_label"], df["judge_label"]
    print(f"agreement (3-way): {(human == judge).mean():.2f}")
    print(f"Cohen's kappa:     {cohen_kappa_score(human, judge):.2f}")
    binary_h, binary_j = human == "grounded", judge == "grounded"
    print(f"agreement (binary): {(binary_h == binary_j).mean():.2f}")
    print(
        pd.DataFrame(
            confusion_matrix(human, judge, labels=LABELS),
            index=[f"human:{x}" for x in LABELS],
            columns=LABELS,
        )
    )
    misses = df[human != judge][["id", "human_label", "judge_label", "answer"]]
    misses["answer"] = misses["answer"].str.slice(0, 42)
    print(misses.to_string(index=False))
