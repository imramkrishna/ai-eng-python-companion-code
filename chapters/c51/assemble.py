import re
s=open('chapter.tmpl.md').read()
def inc(m):
    path=m.group(1); code=open(path).read().rstrip('\n')
    return f'```python title="{path}"\n{code}\n```'
s=re.sub(r'^@@(\S+)@@$', inc, s, flags=re.M)
open('/home/claude/pybook/src/c51-1-finetuning.md','w').write(s)
