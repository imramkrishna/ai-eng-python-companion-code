"""Turn a script of REPL chunks into a real pycon transcript.

Chunks are separated by lines containing only '#---'. Each chunk is executed in a
shared namespace; if its last statement is an expression, its repr is printed,
just like the interactive interpreter. Warnings print as '<stdin>:1: Cat: msg'.
Exceptions print a short traceback tail like the REPL.
Usage: python3 pycon.py session.py > session.txt
"""

import ast
import contextlib
import io
import sys
import traceback
import warnings

src = open(sys.argv[1]).read()
chunks = [c.strip("\n") for c in src.split("\n#---\n") if c.strip()]
ns: dict = {"__name__": "__main__"}
out = sys.stdout


def show_warning(message, category, filename, lineno, file=None, line=None):
    first = str(message).split("\n")[0]
    out.write(f"<stdin>:1: {category.__name__}: {first}\n")


warnings.showwarning = show_warning
warnings.simplefilter("always")

for chunk in chunks:
    lines = chunk.split("\n")
    hidden = lines[0].startswith("#hide")
    tree = ast.parse(chunk)
    for stmt in tree.body:
        seg = lines[stmt.lineno - 1 : stmt.end_lineno]
        if not hidden:
            for i, ln in enumerate(seg):
                out.write((">>> " if i == 0 else "... ") + ln + "\n")
            if isinstance(stmt, (ast.For, ast.With, ast.If, ast.FunctionDef,
                                 ast.While, ast.Try, ast.ClassDef)):
                out.write("...\n")
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                if isinstance(stmt, ast.Expr):
                    val = eval(compile(ast.Expression(stmt.value), "<stdin>", "eval"), ns)
                    if val is not None:
                        print(repr(val))
                else:
                    mod = ast.Module([stmt], type_ignores=[])
                    exec(compile(mod, "<stdin>", "exec"), ns)
        except Exception as exc:  # noqa: BLE001
            buf.write("Traceback (most recent call last):\n  ...\n")
            buf.write("".join(traceback.format_exception_only(type(exc), exc)))
        if not hidden:
            out.write(buf.getvalue())
