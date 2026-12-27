import re, subprocess, os
s=open('chapter.src.md').read()
def inc(m):
    path, rng = m.group(1), m.group(2)
    lines=open(path).read().rstrip('\n').split('\n')
    if rng:
        a,b=map(int,rng.split('-')); lines=lines[a-1:b]
    return '\n'.join(lines).rstrip('\n')
s=re.sub(r'@@INCLUDE ([^:@]+)(?::(\d+-\d+))?@@', inc, s)
env=dict(os.environ, MATPLOTLIBRC='/home/claude/pybook/tools/matplotlibrc')
out=lambda *a: subprocess.run(a,capture_output=True,text=True,env=env).stdout.rstrip()
outs={'memory':out('python3','scripts/memory_math.py'),'bench':open('bench_out.txt').read().rstrip(),
'compare':open('compare_out.txt').read().rstrip(),'breakeven':out('python3','scripts/breakeven.py'),
'coldwarm':"""cold: ttft 3.03s total 3.99s | server eval 0.95s for 36 tokens = 36.7 tok/s
warm: ttft 0.48s total 1.44s | server eval 0.96s for 36 tokens = 36.4 tok/s
warm: ttft 0.38s total 1.32s | server eval 0.94s for 36 tokens = 37.1 tok/s""",
'routing':"""INTERNAL     -> openai:gpt-5.4-mini (provider region)
CONFIDENTIAL -> ollama:qwen3:8b (Kathmandu office)
RESTRICTED   -> ollama:qwen3:8b (Kathmandu office)"""}
for k,v in outs.items(): s=s.replace(f'@@OUTPUT {k}@@',v)
assert '@@' not in s
open('/home/claude/pybook/src/c50-1-local-vs-frontier.md','w').write(s)
