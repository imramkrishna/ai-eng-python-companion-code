import re, subprocess, sys
from pathlib import Path
s = Path("draft.md").read_text()
def inc(m):
    path, lang, title = [x.strip() for x in m.group(1).split("|")]
    body = Path(path).read_text().rstrip("\n")
    return f'```{lang} title="{title}"\n{body}\n```'
def run(m):
    out = subprocess.run([sys.executable, m.group(1).strip()], capture_output=True, text=True, check=True)
    return out.stdout.rstrip("\n")
s = re.sub(r"^@@include (.+?)@@$", inc, s, flags=re.M)
s = re.sub(r"^@@run (.+?)@@$", run, s, flags=re.M)
Path("/home/claude/pybook/src/c29-1-embeddings.md").write_text(s)
