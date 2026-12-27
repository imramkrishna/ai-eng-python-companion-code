"""Assemble the chapter: @@INCLUDE path | title@@ and @@PICK path names | title@@."""
import ast, re, sys, textwrap
from pathlib import Path

def pick(path, names):
    src = Path(path).read_text()
    lines = src.splitlines()
    tree = ast.parse(src)
    out = []
    wanted = [n.strip() for n in names.split(",")]
    nodes = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            nodes.setdefault(node.name, node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            tgt = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(tgt, ast.Name):
                nodes.setdefault(tgt.id, node)
    kinds = []
    for n in wanted:
        node = nodes[n]
        kinds.append(isinstance(node, (ast.Assign, ast.AnnAssign)))
        start = min([d.lineno for d in getattr(node, "decorator_list", [])] + [node.lineno])
        seg = "\n".join(lines[start - 1: node.end_lineno])
        out.append(textwrap.dedent(seg))
    res = out[0]
    for prev, cur, code in zip(kinds, kinds[1:], out[1:]):
        res += ("\n" if prev and cur else "\n\n\n") + code
    return res

def sub(m):
    kind, rest = m.group(1), m.group(2)
    if kind == "INCLUDE":
        path, title = [x.strip() for x in rest.split("|")]
        code = Path(path).read_text().rstrip("\n")
    else:
        spec, title = [x.strip() for x in rest.split("|")]
        path, names = spec.split(" ", 1)
        code = pick(path, names)
    return f'```python title="{title}"\n{code}\n```'

t = Path("chapter.tmpl.md").read_text()
def node_src(path, name, dedent):
    src = Path(path).read_text(); lines = src.splitlines()
    for node in ast.walk(ast.parse(src)):
        if getattr(node, "name", None) == name:
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            seg = "\n".join(lines[start - 1: node.end_lineno])
            return textwrap.dedent(seg) if dedent else seg
    raise KeyError(name)

def inline(m):
    kind, rest = m.group(1), m.group(2).strip()
    if kind == "INCLUDE_RAW":
        return Path(rest).read_text().rstrip("\n")
    path, arg = rest.split(" ", 1)
    if kind == "PICK":
        return pick(path, arg)
    if kind == "BODY":
        return node_src(path, arg, False)
    if kind == "PLAIN":
        return node_src(path, arg, True)
    if kind == "TAIL":
        text = Path(path).read_text()
        return text[text.index("\n" + arg) + 1:].rstrip("\n")

t = re.sub(r"^@@(INCLUDE) (.+?)@@$", sub, t, flags=re.M)
t = re.sub(r"^@@(BODY|PLAIN|TAIL|INCLUDE_RAW|PICK) (.+?)@@$", inline, t, flags=re.M)
Path("/home/claude/pybook/src/c52-1-pr-triage.md").write_text(t)
