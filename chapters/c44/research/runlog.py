"""Append one JSON line per experiment run: what you ran, on what, and what you got."""

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

LOG = Path("research/runs.jsonl")


def fingerprint(paths: list[Path]) -> str:
    """Hash the input files so a silently edited dataset shows up in the log."""
    digest = hashlib.sha256()
    for path in sorted(paths):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
        )
        return out.stdout.strip() or "no-git"
    except FileNotFoundError:
        return "no-git"


def log_run(name: str, config: dict, results: dict, inputs: list[Path]) -> dict:
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "name": name,
        "commit": git_commit(),
        "python": platform.python_version(),
        "data": fingerprint(inputs),
        "config": config,
        "results": results,
    }
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry
