"""Drive the real CPython REPL through a pty and print a clean transcript.

Usage: python3 repl.py session.txt [--cwd DIR]
"""
import os, pty, select, sys, re

src = open(sys.argv[1]).read()
cwd = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "--cwd" else os.getcwd()
env = dict(os.environ, PYTHON_BASIC_REPL="1", TERM="dumb", PYTHON_COLORS="0",
           NO_COLOR="1", PYTHONHASHSEED="0")
pid, fd = pty.fork()
if pid == 0:
    os.chdir(cwd)
    os.execvpe("python3", ["python3", "-q"], env)
out = b""
def drain(t):
    global out
    while True:
        r, _, _ = select.select([fd], [], [], t)
        if not r:
            return
        try:
            data = os.read(fd, 65536)
        except OSError:
            return
        if not data:
            return
        out += data
drain(1.0)
for line in src.splitlines():
    os.write(fd, (line + "\n").encode())
    drain(0.25 if not line.startswith("#slow") else 3)
os.write(fd, b"\x04")
drain(0.5)
text = out.decode().replace("\r\n", "\n")
text = re.sub(r">>> \^D\s*$", "", text).rstrip()
lines = []
for l in text.split("\n"):
    if l == "... ":
        l = "..."
    lines.append(l.rstrip())
print("\n".join(lines))
