import matplotlib.pyplot as plt
import numpy as np

chunkers = ["fixed", "recursive", "markdown", "semantic"]
mrr = {
    "vector": [0.70, 0.66, 0.73, 0.69],
    "keyword": [0.90, 0.86, 0.88, 0.88],
    "hybrid": [0.85, 0.80, 0.85, 0.84],
}
x = np.arange(len(chunkers))
fig, ax = plt.subplots(figsize=(7, 3.4))
for i, (mode, values) in enumerate(mrr.items()):
    bars = ax.bar(x + (i - 1) * 0.26, values, width=0.24, label=mode)
    ax.bar_label(bars, fmt="%.2f", fontsize=7, padding=2)
ax.set_xticks(x, chunkers)
ax.set_ylim(0, 1.05)
ax.set_ylabel("MRR (27 questions)")
ax.legend(ncols=3, loc="upper center", bbox_to_anchor=(0.5, -0.1), frameon=False)
fig.tight_layout()
fig.savefig("/home/claude/pybook/figures/c29-retrieval-mrr.png", dpi=200)
