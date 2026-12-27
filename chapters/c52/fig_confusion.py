import asyncio
from pathlib import Path

import matplotlib.pyplot as plt

from prtriage.classify import RuleClassifier
from prtriage.evals import CATEGORIES, evaluate, load_cases

cases = load_cases(Path("evals/labeled_prs.jsonl"))
m = asyncio.run(evaluate(RuleClassifier(), cases)).matrix()
fig, ax = plt.subplots(figsize=(5.2, 4.2))
ax.imshow(m, cmap="Blues", vmin=0, vmax=m.max())
for i in range(4):
    for j in range(4):
        ax.text(j, i, m[i, j], ha="center", va="center",
                color="white" if m[i, j] > m.max() / 2 else "#333333")
ax.set_xticks(range(4), CATEGORIES)
ax.set_yticks(range(4), CATEGORIES)
ax.set(xlabel="Predicted", ylabel="Expected", title="Rule classifier, 30 labeled PRs")
ax.grid(False)
fig.tight_layout()
fig.savefig("/home/claude/pybook/figures/c52-confusion.png", dpi=200)
