"""Run a pycon script: blocks separated by blank lines; print transcript."""
import code, contextlib, io, os, sys, traceback
sys.path.insert(0, "/home/claude/work/c22/web")
os.chdir("/home/claude/work/c22/web")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
os.environ["POSTGRES_DB"] = "c22"
import django
django.setup()
src = open(os.path.join("/home/claude/work/c22/tx", sys.argv[1])).read()
ns = {"__name__": "__console__"}


def statements(lines):
    cur = []
    for l in lines:
        if cur and not l.startswith((" ", ")", "]", "}", "else", "except", "finally")):
            yield cur
            cur = []
        cur.append(l)
    if cur:
        yield cur


for block in src.split("\n\n"):
    if not block.strip():
        continue
    hidden = block.startswith("#!")
    if hidden:
        block = block[2:]
    for st in statements(block.rstrip("\n").split("\n")):
        if not hidden:
            for i, l in enumerate(st):
                print((">>> " if i == 0 else "... ") + l)
            if len(st) > 1 and st[-1].startswith(" "):
                print("...")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                exec(compile("\n".join(st) + "\n", "<console>", "single"), ns)
            except Exception:
                et, ev, tb = sys.exc_info()
                mod = "" if et.__module__ == "builtins" else et.__module__ + "."
                print("Traceback (most recent call last):\n  ...")
                print(f"{mod}{et.__name__}: {ev}")
        if not hidden:
            sys.stdout.write(buf.getvalue())
