"""Run both scripted Atlas versions over golden v2 and score every case."""

import json
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .atlas_sut import AtlasRun, ScriptedAtlas
from .checks import check
from .golden_v2 import GoldenCase, load_golden_v2
from .offline_retriever import BM25Retriever

DATA = Path("data")


def run_all(atlas: ScriptedAtlas, cases: list[GoldenCase]) -> dict[str, AtlasRun]:
    return {
        c.id: atlas.run(c.question, c.attack.poisoned_context if c.attack else None)
        for c in cases
    }


def score(cases: list[GoldenCase], runs: dict[str, AtlasRun]) -> pd.DataFrame:
    rows = []
    for c in cases:
        r = check(c, runs[c.id].answer)
        rows.append({**asdict(r), "passed": r.passed, "leaked": bool(r.leaked)})
    return pd.DataFrame(rows).set_index("id")


def main() -> None:
    cases = load_golden_v2(DATA / "eval/atlas_golden_v2.jsonl", DATA / "docs")
    retriever = BM25Retriever.from_dir(DATA / "docs")
    out = {}
    for name, guarded in [("naive", False), ("guarded", True)]:
        atlas = ScriptedAtlas(retriever, DATA / "pulse_hourly_2025.csv", guarded)
        runs = run_all(atlas, cases)
        df = score(cases, runs)
        out[name] = df.groupby("category")["passed"].mean()
        df.to_json(f"results_{name}.json", orient="index", indent=1)
        Path(f"runs_{name}.json").write_text(
            json.dumps({k: asdict(v) for k, v in runs.items()}, indent=1)
        )
        print(
            f"{name:8} pass rate {df['passed'].mean():.3f}  leaks {df['leaked'].sum()}"
        )
    table = pd.DataFrame(out).round(2)
    table.loc["ALL"] = [
        pd.read_json(f"results_{n}.json", orient="index")["passed"].mean().round(2)
        for n in table.columns
    ]
    print(table)


if __name__ == "__main__":
    main()
