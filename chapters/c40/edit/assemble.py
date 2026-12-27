"""Rebuild the chapter from new prose files, reusing code blocks from the draft."""
import re, sys
from pathlib import Path
draft = Path('/home/claude/work/c40/draft1.md').read_text()
blocks = {}
for m in re.finditer(r'```(\w+)([^\n]*)\n(.*?)```\n', draft, re.S):
    t = re.search(r'(?:title|caption)="([^"]*)"', m.group(2))
    blocks[t.group(1) if t else m.group(2)] = m.group(0)
src = Path(sys.argv[1]).read_text()
def sub(m):
    key = m.group(1)
    if key not in blocks:
        sys.exit(f"missing block {key!r}")
    return blocks[key].rstrip('\n')
out = re.sub(r'\{\{BLOCK:(.+?)\}\}', sub, src)
Path('/home/claude/pybook/src/c40-1-capstones.md').write_text(out)
print("ok", len(out.split()))
