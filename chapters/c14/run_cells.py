import contextlib, io, sys
from pathlib import Path
ns = {}
for f in sorted(Path("cells").glob("*.py")):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(f.read_text(), str(f), "exec"), ns)
    f.with_suffix(".out").write_text(buf.getvalue())
    print(f"== {f.name}\n{buf.getvalue()}", file=sys.__stdout__)
