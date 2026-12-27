import re
from pathlib import Path

root = Path("/home/claude/work/c11")
t = (root / "chapter.tmpl.md").read_text()


def file_repl(m):
    spec = m.group(1).split()
    lines = (root / spec[0]).read_text().rstrip("\n").split("\n")
    if len(spec) > 1:
        a, b = map(int, spec[1].split("-"))
        lines = lines[a - 1 : b]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def out_repl(m):
    text = (root / "out" / f"{m.group(1)}.txt").read_text().rstrip("\n")
    if m.group(1) == "pytest":
        text = "\n".join(text.split("\n")[-2:])
    return text


t = re.sub(r"@@file ([^@]+)@@", file_repl, t)
t = re.sub(r"@@out (\w+)@@", out_repl, t)
Path("/home/claude/pybook/src/c11-1-cleaning.md").write_text(t)
