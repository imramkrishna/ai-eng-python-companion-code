import re
from pathlib import Path

root = Path(__file__).parent
tmpl = (root / "chapter.tmpl.md").read_text()
out = re.sub(
    r"^@@(.+?)@@$",
    lambda m: (root / m.group(1)).read_text().rstrip("\n"),
    tmpl,
    flags=re.M,
)
Path("/home/claude/pybook/src/c06-1-concurrency.md").write_text(out)
