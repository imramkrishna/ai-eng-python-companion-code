"""Replay a REPL session file and print a faithful >>> transcript."""
import code, contextlib, io, sys

src = open(sys.argv[1]).read().split("\n")
console = code.InteractiveConsole()
out = []
more = False
for line in src:
    prompt = "... " if more else ">>> "
    out.append(prompt + line if line or more else ">>> ")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        more = console.push(line)
    text = buf.getvalue()
    if text:
        out.extend(text.rstrip("\n").split("\n"))
# drop trailing blank prompt
while out and out[-1] in (">>> ", "... "):
    out.pop()
print("\n".join(l.rstrip() for l in out))
