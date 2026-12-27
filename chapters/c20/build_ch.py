import re
s=open("chapter.tmpl.md").read()
s=s.replace('line 83, in wrapped','line 79, in wrapped')
s=re.sub(r"@@FILE:([^@]+)@@",lambda m:open(m.group(1)).read().rstrip("\n"),s)
open("/home/claude/pybook/src/c20-1-backends.md","w").write(s)
