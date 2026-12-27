import re, subprocess, sys
src = open("/home/claude/pybook/build.py").read()
ns = {}
exec(re.search(r"PRESETS = \{.*?\n\}\n", src, re.S).group(0), ns)
exec(re.search(r'DOT_HEADER = """.*?"""\n', src, re.S).group(0), ns)
body = open(sys.argv[1]).read()
for k, v in ns["PRESETS"].items():
    body = body.replace(k, v)
dot = ns["DOT_HEADER"] + body + "\n}\n"
subprocess.run(["dot", "-Tpng", "-Gdpi=90", "-o", sys.argv[2]], input=dot, text=True, check=True)
svg = subprocess.run(["dot", "-Tsvg"], input=dot, text=True, capture_output=True).stdout
print(re.search(r'width="([\d.]+)pt" height="([\d.]+)pt"', svg).groups())
