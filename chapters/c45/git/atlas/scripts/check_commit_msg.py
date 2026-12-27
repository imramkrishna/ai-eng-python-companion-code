"""commit-msg hook: enforce Conventional Commits on the subject line."""

import re
import sys
from pathlib import Path

TYPES = "build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test"
PATTERN = re.compile(rf"^({TYPES})(\([a-z0-9-]+\))?(!)?: \S.{{0,70}}$")
SKIP_PREFIXES = ("Merge ", "Revert ", "fixup! ", "squash! ")


def main(argv: list[str]) -> int:
    subject = Path(argv[1]).read_text(encoding="utf-8").splitlines()[0].strip()
    if subject.startswith(SKIP_PREFIXES) or PATTERN.match(subject):
        return 0
    print(f"commit-msg: not a conventional commit: {subject!r}", file=sys.stderr)
    print("  expected: <type>(<scope>)!: <summary>   e.g.", file=sys.stderr)
    print("  feat(rag): add reranker stage", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
