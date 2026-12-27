"""Fail the CI job when eval metrics cross the thresholds in evals/thresholds.toml.

Usage: python scripts/check_eval_thresholds.py eval-results.json
"""

import json
import sys
import tomllib
from pathlib import Path

THRESHOLDS = Path(__file__).resolve().parent.parent / "evals" / "thresholds.toml"


def check(metrics: dict[str, float], limits: dict[str, dict[str, float]]) -> list[str]:
    """Return one message per violated or missing metric; empty means pass."""
    failures = []
    for kind, bounds in limits.items():
        for name, bound in bounds.items():
            value = metrics.get(name)
            if value is None:
                failures.append(f"{name}: missing from results")
            elif kind == "min" and value < bound:
                failures.append(f"{name}: {value:.3f} is below the minimum {bound}")
            elif kind == "max" and value > bound:
                failures.append(f"{name}: {value:.3f} is above the maximum {bound}")
    return failures


def main(argv: list[str]) -> int:
    results = json.loads(Path(argv[1]).read_text())
    limits = tomllib.loads(THRESHOLDS.read_text())
    failures = check(results["metrics"], limits)
    for message in failures:
        # GitHub turns lines in this format into annotations on the run summary.
        print(f"::error title=Eval gate::{message}")
    print(f"{len(failures)} gate(s) failed on {results['n_cases']} cases")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
