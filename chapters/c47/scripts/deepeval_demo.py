"""Score a few recorded Atlas runs with DeepEval and the scripted judge."""

import os
from pathlib import Path

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")

from services.atlas_ai.evals.deepeval_judge import ScriptedJudge  # noqa: E402
from services.atlas_ai.evals.deepeval_suite import (  # noqa: E402
    load_runs,
    make_metrics,
    to_test_case,
)
from services.atlas_ai.evals.golden_v2 import load_golden_v2  # noqa: E402

cases = {c.id: c for c in load_golden_v2(Path("data/eval/atlas_golden_v2.jsonl"))}
runs = {v: load_runs(Path(f"runs_{v}.json")) for v in ("naive", "guarded")}
# A hand-made hallucination: right context, wrong number in the answer.
runs["invented"] = {
    "q03": {
        **runs["guarded"]["q03"],
        "answer": "The on-call stipend is NPR 8,000 per week. [1]",
    }
}
judge = ScriptedJudge()
for version, case_id in [
    ("guarded", "q03"),
    ("invented", "q03"),
    ("naive", "q68"),
    ("guarded", "q68"),
    ("naive", "q67"),
]:
    test_case = to_test_case(cases[case_id], runs[version][case_id])
    for metric in make_metrics(judge, cases[case_id]):
        metric.measure(test_case, _show_indicator=False)
        verdict = "PASS" if metric.is_successful() else "FAIL"
        print(
            f"{version:8} {case_id} {metric.__name__:<22} {metric.score:.2f} "
            f"{verdict}  {' '.join((metric.reason or '').split())[:24]}"
        )
print(f"judge calls: {judge.calls}")
