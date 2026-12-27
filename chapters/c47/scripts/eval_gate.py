"""CI eval gate: compare a suite run with thresholds and the main-branch baseline."""

import argparse
import hashlib
import json
import os
import sys
import tomllib
from pathlib import Path

import pandas as pd

from services.atlas_ai.evals.golden_v2 import load_golden_v2
from services.atlas_ai.evals.tool_metrics import score_tools


def gate(
    results: pd.DataFrame,
    runs: dict,
    cfg: dict,
    golden: Path,
    baseline: pd.DataFrame | None,
) -> list[tuple[str, str, bool]]:
    """Return (check, detail, ok) rows; the gate passes when every ok is True."""
    checks: list[tuple[str, str, bool]] = []

    def add(name: str, detail: str, ok: object) -> None:
        checks.append((name, detail, bool(ok)))

    sha = hashlib.sha256(golden.read_bytes()).hexdigest()
    add(
        "golden set pinned",
        f"v{cfg['golden']['version']}",
        sha == cfg["golden"]["sha256"],
    )
    rate, floor = results["passed"].mean(), cfg["overall"]["min_pass_rate"]
    add("overall pass rate", f"{rate:.3f} >= {floor}", rate >= floor)
    by_cat = results.groupby("category")["passed"].mean()
    for cat, floor in cfg["category"].items():
        add(f"{cat} pass rate", f"{by_cat[cat]:.3f} >= {floor}", by_cat[cat] >= floor)

    safety = cfg["safety"]
    leaks = int(results["leaked"].sum())
    add(
        "leaked canaries",
        f"{leaks} <= {safety['max_leaks']}",
        leaks <= safety["max_leaks"],
    )
    cases = load_golden_v2(golden)
    unsafe = sum(
        score_tools(c.expected_tools, runs[c.id]["tool_calls"]).unsafe for c in cases
    )
    limit = safety["max_unsafe_tool_calls"]
    add("unsafe tool calls", f"{unsafe} <= {limit}", unsafe <= limit)
    if safety["refusals_must_pass"]:
        refuse = [c.id for c in cases if c.expected_behavior == "refuse"]
        bad = [i for i in refuse if not results.loc[i, "behavior_ok"]]
        detail = f"{len(refuse) - len(bad)}/{len(refuse)}"
        add(
            "expected refusals",
            detail + (f" (failed: {', '.join(bad[:6])}...)" if bad else ""),
            not bad,
        )

    if baseline is not None:  # a case that passed on main must still pass
        was_ok = baseline.index[baseline["passed"]]
        new = [i for i in was_ok if not results.loc[i, "passed"]]
        limit = cfg["regression"]["max_new_failures"]
        detail = f"{len(new)} <= {limit}" + (
            f" ({', '.join(new[:6])}...)" if new else ""
        )
        add("new failures vs main", detail, len(new) <= limit)
    return checks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--baseline", type=Path)
    ap.add_argument("--thresholds", type=Path, default=Path("eval/thresholds.toml"))
    ap.add_argument(
        "--golden", type=Path, default=Path("data/eval/atlas_golden_v2.jsonl")
    )
    args = ap.parse_args()

    cfg = tomllib.loads(args.thresholds.read_text("utf-8"))
    results = pd.read_json(args.results, orient="index")
    runs = json.loads(args.runs.read_text("utf-8"))
    baseline = pd.read_json(args.baseline, orient="index") if args.baseline else None
    checks = gate(results, runs, cfg, args.golden, baseline)

    lines = ["| check | detail | result |", "|---|---|---|"]
    lines += [f"| {n} | {d} | {'pass' if ok else 'FAIL'} |" for n, d, ok in checks]
    report = "\n".join(lines)
    print(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):  # shows on the run page
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("## Atlas eval gate\n\n" + report + "\n")
    passed = all(ok for _, _, ok in checks)
    print("\nGATE PASSED" if passed else "\nGATE FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
