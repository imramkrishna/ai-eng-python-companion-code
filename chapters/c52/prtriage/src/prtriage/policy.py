"""Deterministic triage policy: risk signals, reviewer routing and the proposal.

None of this asks a model. Rules that must hold no matter what a PR says live here."""

from pathlib import PurePosixPath

RISK_RULES = [
    ("migrations/**", "changes a database migration"),
    (".github/workflows/**", "changes a CI/CD workflow"),
    ("**/auth/**", "touches authentication code"),
    ("**/settings*.py", "changes application settings"),
    ("Dockerfile", "changes the container build"),
    ("infra/**", "changes infrastructure"),
    ("pyproject.toml", "changes dependencies"),
    ("uv.lock", "changes dependencies"),
]
DOC_PATTERNS = ["docs/**", "*.md", "**/*.md", "*.rst"]
OWNERS = {  # a CODEOWNERS file, as data; first match wins
    "migrations/**": ["ram-y", "maya-platform"],
    ".github/**": ["maya-platform"],
    "src/pulse/**": ["anjali-dev", "ram-y"],
    "web/**": ["bikash-k", "anjali-dev"],
    "docs/**": ["sita-ops"],
}
FALLBACK_REVIEWERS = ["maya-platform"]
LARGE_DIFF_LINES = 400


def _matches(path: str, pattern: str) -> bool:
    return PurePosixPath(path).full_match(pattern)


def compute_signals(diff: dict, ci: dict) -> dict:
    files = [f["filename"] for f in diff["files"]]
    reasons = sorted(
        {why for f in files for pattern, why in RISK_RULES if _matches(f, pattern)}
    )
    size = diff["total_additions"] + diff["total_deletions"]
    if size > LARGE_DIFF_LINES:
        reasons.append(f"large diff ({size} changed lines)")
    return {
        "risk_reasons": reasons,
        "docs_only": bool(files)
        and all(any(_matches(f, p) for p in DOC_PATTERNS) for f in files),
        "touches_tests": any(f.startswith("tests/") for f in files),
        "size": size,
        "ci_state": ci["state"],
    }


def pick_reviewers(files: list[str], author: str, limit: int = 2) -> list[str]:
    picked: list[str] = []
    for f in files:
        for pattern, owners in OWNERS.items():
            if _matches(f, pattern):
                picked += [o for o in owners if o != author and o not in picked]
                break
    return (picked or [r for r in FALLBACK_REVIEWERS if r != author])[:limit]


def propose(diff: dict, signals: dict, classification: dict) -> dict:
    category = classification["category"]
    if category == "risky":
        labels = ["risk:high", "needs:senior-review"]
    else:
        labels = [f"type:{category}"]
    if signals["ci_state"] in ("failure", "pending"):
        labels.append(f"ci:{signals['ci_state']}")
    reviewers = pick_reviewers([f["filename"] for f in diff["files"]], diff["author"])
    risk = "; ".join(signals["risk_reasons"]) or "no risk rules matched"
    comment = "\n".join(
        [
            "**Automated triage** (proposed by the triage agent, approved by a human)",
            "",
            classification["summary"],
            "",
            f"- Category: `{category}`",
            f"- CI: `{signals['ci_state']}`",
            f"- Risk: {risk}",
            f"- Size: {signals['size']} changed lines",
        ]
    )
    return {"labels": labels, "reviewers": reviewers, "comment": comment}
