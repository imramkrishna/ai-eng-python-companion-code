"""Run a pycon-style input file (lines starting '>>> ' / '... ') and print a transcript."""
import code, io, sys, contextlib
src = open(sys.argv[1]).read().splitlines()
console = code.InteractiveConsole(locals={"__name__": "__main__"}, filename="<stdin>")
out = []
buf = io.StringIO()
for line in src:
    if not (line.startswith(">>> ") or line.startswith("... ") or line in (">>>", "...")):
        continue
    out.append(line)
    stmt = line[4:]
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        more = console.push(stmt)
    text = buf.getvalue(); buf.seek(0); buf.truncate()
    if text:
        out.append(text.rstrip("\n"))
print("\n".join(out))
