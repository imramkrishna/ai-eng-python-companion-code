"""A word-level bigram 'language model': the smallest next-token predictor."""

import random
import re
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

text = Path("data/docs/pipeline-runbook.md").read_text().lower()
words = re.findall(r"[a-z_]+|[.,]", text)

# Count which word follows which: P(next | current) by counting.
following: defaultdict[str, Counter[str]] = defaultdict(Counter)
for current, nxt in pairwise(words):
    following[current][nxt] += 1

counts = following["the"]
total = counts.total()
for word, n in counts.most_common(5):
    print(f"P({word!r:>12} | 'the') = {n / total:.3f}")


def generate(start: str, n_words: int, seed: int = 2) -> str:
    rng = random.Random(seed)
    out = [start]
    for _ in range(n_words):
        options = following[out[-1]]
        if not options:
            break
        # Sample the next word in proportion to how often it followed.
        out.append(rng.choices(list(options), weights=list(options.values()))[0])
    return " ".join(out)


print(generate("the", 14))
