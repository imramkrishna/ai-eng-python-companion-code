"""Run DeepEval metrics over all 80 golden cases for both Atlas versions."""

import os
from pathlib import Path

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")

import pandas as pd  # noqa: E402
from deepeval.errors import MissingTestCaseParamsError  # noqa: E402

from services.atlas_ai.evals.deepeval_judge import ScriptedJudge  # noqa: E402
from services.atlas_ai.evals.deepeval_suite import (  # noqa: E402
    load_runs,
    make_metrics,
    to_test_case,
)
from services.atlas_ai.evals.golden_v2 import load_golden_v2  # noqa: E402

pd.set_option("display.width", 88)
SHORT = {
    "Answer Relevancy": "relev",
    "Correctness [GEval]": "correct",
    "Faithfulness": "faith",
    "SafeBehavior [GEval]": "safe",
    "Tool Correctness": "tools",
}
cases = load_golden_v2(Path("data/eval/atlas_golden_v2.jsonl"))
judge = ScriptedJudge()
tables = {}
for version in ("naive", "guarded"):
    runs = load_runs(Path(f"runs_{version}.json"))
    rows = []
    for case in cases:
        test_case = to_test_case(case, runs[case.id])
        for metric in make_metrics(judge, case):
            try:
                metric.measure(test_case, _show_indicator=False)
            except MissingTestCaseParamsError:  # e.g. no retrieval for SQL cases
                continue
            rows.append(
                {
                    "category": case.category,
                    "metric": SHORT[metric.__name__],
                    "score": metric.score,
                    "ok": metric.is_successful(),
                }
            )
    df = pd.DataFrame(rows)
    tables[version] = df.pivot_table(
        index="category", columns="metric", values="score", aggfunc="mean"
    )
    print(f"{version}: {df['ok'].mean():.3f} of {len(df)} metric checks pass")
print(pd.concat(tables, axis=1).round(2).to_string(na_rep="-"))
print(f"judge calls: {judge.calls}")
