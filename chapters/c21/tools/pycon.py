"""Run a snippet file as if typed into a REPL; print a pycon transcript.
Statements separated by blank lines; continuation lines get '... '."""
import code, sys, os
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
import django; django.setup()
src = open(sys.argv[1]).read().strip("\n").split("\n\n")
con = code.InteractiveConsole()
for block in src:
    lines = block.split("\n")
    for i, l in enumerate(lines):
        print((">>> " if i == 0 else "... ") + l)
    if len(lines) > 1:
        print("...")
    for l in lines:
        con.push(l)
    con.push("")
