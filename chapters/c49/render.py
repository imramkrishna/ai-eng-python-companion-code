import re, pathlib
root = pathlib.Path("/home/claude/work/c49")
t = (root / "chapter.tmpl.md").read_text()
def inc(m):
    path, rng = m.group(1), m.group(2)
    lines = (root / path).read_text().rstrip("\n").split("\n")
    if rng:
        a, b = map(int, rng.split("-")); lines = lines[a - 1 : b]
    while lines and not lines[0].strip(): lines.pop(0)
    while lines and not lines[-1].strip(): lines.pop()
    return "\n".join(lines)
t = re.sub(r"@@include (\S+)(?: (\d+-\d+))?@@", inc, t)
t = re.sub(r"@@run (\S+)@@", lambda m: (root / "out" / m.group(1)).read_text().rstrip("\n"), t)
pathlib.Path("/home/claude/pybook/src/c49-1-phoenix.md").write_text(t)
print(len(re.findall(r"\S+", t)), "words")
