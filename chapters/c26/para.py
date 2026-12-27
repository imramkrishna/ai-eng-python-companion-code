p='/home/claude/pybook/src/c26-1-llms.md'
def apply(edits):
    edits = sorted(edits, key=lambda e: e[1] is not None)
    s=open(p).read()
    for prefix,new in edits:
        assert s.count(prefix)==1, prefix
        a=s.index(prefix)
        sep = "\n" if prefix.startswith(("- ", "1. ", "2. ", "3. ", "4. ")) else "\n\n"
        b=s.find(sep,a)
        s=s[:a]+new+s[b:] if new is not None else s[:a]+s[b+len(sep):]
    open(p,'w').write(s)
