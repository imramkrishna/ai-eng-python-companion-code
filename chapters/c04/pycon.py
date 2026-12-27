"""Replay a REPL session: python pycon.py session.txt (lines as typed)."""
import code
import sys

console = code.InteractiveConsole()
more = False
for line in open(sys.argv[1]).read().splitlines():
    print(("... " if more else ">>> ") + line if line else ("..." if more else ">>>"))
    sys.stdout.flush()
    more = console.push(line)
