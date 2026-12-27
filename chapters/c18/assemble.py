import re, sys
from pathlib import Path
W = Path("/home/claude/work/c18")
t = (W / "chapter.tmpl.md").read_text()
LANG = {".py": "python", ".sql": "sql", ".sh": "bash"}
def rng(lines, spec):
    if not spec: return lines
    a, b = map(int, spec.split("-")); return lines[a-1:b]
def strip_blank(lines):
    while lines and not lines[0].strip(): lines = lines[1:]
    while lines and not lines[-1].strip(): lines = lines[:-1]
    return lines
def file_repl(m):
    path, spec = m.group(1), m.group(2)
    lines = strip_blank(rng((W / path).read_text().splitlines(), spec))
    title = path if not spec else f"{path} ({'continued' if not spec.startswith('1-') else 'part 1'})"
    lang = LANG[Path(path).suffix]
    return f'```{lang} title="{title}"\n' + "\n".join(lines) + "\n```"
def out_repl(m):
    path, spec = m.group(1), m.group(2)
    lines = strip_blank(rng((W / path).read_text().splitlines(), spec))
    if lines[0].startswith("$ "):
        return '```console title="Terminal"\n' + "\n".join(lines) + "\n```"
    return '```output title="Output"\n' + "\n".join(lines) + "\n```"
t = re.sub(r"@@FILE (\S+?)(?: (\d+-\d+))?@@", file_repl, t)
t = re.sub(r"@@OUT (\S+?)(?: (\d+-\d+))?@@", out_repl, t)
def pick(path, spec):
    lines = (W / path).read_text().splitlines(); out = []
    for part in spec.split(","):
        if ":" in part: out.append(part.split(":")[1]); continue
        a, b = map(int, part.split("-")); out += lines[a-1:b]
    return out
def outx(m):
    lines = pick(m.group(1), m.group(2))
    return '```output title="Output"\n' + "\n".join(lines) + "\n```"
t = re.sub(r"@@OUTX (\S+) (\S+)@@", outx, t)
t = re.sub(r"@@RAWX (\S+) (\S+)@@", lambda m: "\n".join(pick(m.group(1), m.group(2))), t)
t = re.sub(r"@@RAW (\S+)@@", lambda m: "\n".join(strip_blank((W / m.group(1)).read_text().splitlines())), t)
Path("/home/claude/pybook/src/c18-1-scheduling.md").write_text(t)
