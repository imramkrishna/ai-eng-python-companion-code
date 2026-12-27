import re
from pathlib import Path
t = Path("chapter.tmpl.md").read_text()
t = re.sub(r"@@include (\S+)@@", lambda m: Path(m.group(1)).read_text().rstrip("\n"), t)
Path("/home/claude/pybook/src/c27-1-calling.md").write_text(t)
