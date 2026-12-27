import asyncio
from pathlib import Path

from prtriage.classify import RuleClassifier
from prtriage.evals import evaluate, load_cases

cases = load_cases(Path("evals/labeled_prs.jsonl"))
report = asyncio.run(evaluate(RuleClassifier(), cases))
print(
    f"cases={len(cases)} accuracy={report.accuracy:.2f} "
    f"risky_recall={report.risky_recall:.2f}\n"
)
print(report.table())
for case_id, expected, predicted in report.errors():
    title = next(c["title"] for c in cases if c["id"] == case_id)
    print(f"{case_id} expected={expected:<7} got={predicted:<7} {title[:40]}")
