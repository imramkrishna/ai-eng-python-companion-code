import re
from pathlib import Path
T = Path("chapter.tmpl.md").read_text()

def code(m):
    name, title = m.group(1).split("|")
    body = Path(f"cells/{name}.py").read_text().rstrip()
    return f'```python title="{title}"\n{body}\n```'

def out(m):
    body = Path(f"cells/{m.group(1)}.out").read_text().rstrip()
    return f'```output title="Output"\n{body}\n```'

def file(m):
    path, lang, title, start, end = m.group(1).split("|")
    lines = Path(path).read_text().rstrip().split("\n")
    i = 0 if start == "START" else lines.index(start)
    j = len(lines) if end == "END" else lines.index(end)
    body = "\n".join(lines[i:j]).strip("\n")
    return f'```{lang} title="{title}"\n{body}\n```'

def run(m):
    body = Path(m.group(1)).read_text().rstrip()
    return f'```console title="Terminal"\n{body}\n```'

T = re.sub(r"@@CODE (.+?)@@", code, T)
T = re.sub(r"@@OUT (.+?)@@", out, T)
T = re.sub(r"@@FILE (.+?)@@", file, T)
T = re.sub(r"@@RUN (.+?)@@", run, T)
assert "@@" not in T
Path("/home/claude/pybook/src/c14-1-eda.md").write_text(T)
