import sys
p="/home/claude/pybook/src/c32-1-agents.md"; s=open(p).read()
def para(prefix, new):
    global s
    a=s.index(prefix); b=s.find("\n\n", a)
    s=s[:a]+new+s[b:]
def block(a_marker, b_marker, new):
    global s
    a=s.index(a_marker); b=s.index(b_marker, a); s=s[:a]+new+s[b:]
exec(open(sys.argv[1]).read())
open(p,"w").write(s)
