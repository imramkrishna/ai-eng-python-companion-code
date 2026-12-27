import re, sys
from pathlib import Path
text = Path(sys.argv[1]).read_text()
out = Path(sys.argv[2])
for m in re.finditer(r'^```(\w+)([^\n]*)\n(.*?)^```$', text, re.M | re.S):
    lang, info, body = m.groups()
    t = re.search(r'title="([^"]+)"', info)
    if lang in ("python", "toml") and t and not t.group(1).endswith("(updated)") and "/" in t.group(1):
        p = out / t.group(1)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)
        print("wrote", p)
