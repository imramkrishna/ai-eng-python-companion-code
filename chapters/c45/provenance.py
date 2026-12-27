"""Record exactly which code produced an eval run or a trained artifact."""

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


class NotAGitRepo(RuntimeError):
    pass


@dataclass(frozen=True)
class Provenance:
    commit: str
    branch: str
    describe: str
    dirty: bool
    changed_files: list[str]


def _git(*args: str, cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise NotAGitRepo(result.stderr.strip() or f"git {args[0]} failed")
    return result.stdout.rstrip("\n")  # keep leading spaces: porcelain uses them


def git_provenance(repo: Path = Path(".")) -> Provenance:
    """Return commit, branch and dirty state; untracked files count as dirty."""
    commit = _git("rev-parse", "HEAD", cwd=repo)
    branch = _git("rev-parse", "--abbrev-ref", "HEAD", cwd=repo)
    describe = _git("describe", "--tags", "--always", "--dirty", cwd=repo)
    status = _git("status", "--porcelain", cwd=repo)
    changed = [line[3:] for line in status.splitlines()]
    return Provenance(commit, branch, describe, bool(changed), changed)


if __name__ == "__main__":
    print(json.dumps(asdict(git_provenance()), indent=2))
