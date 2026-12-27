import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from chunk_experiment import summarize

FIG = "/home/claude/pybook/figures"

# LoRA loss curves
curves = np.load("lora_curves.npy")
fig, ax = plt.subplots(figsize=(7, 3.2))
for r, c in zip([1, 2, 4, 8, 16], curves):
    ax.plot(np.arange(1, len(c) + 1), c, lw=2, label=f"r = {r}")
ax.axhline(0.0025, color="#59636e", lw=1, ls="--")
ax.text(120, 0.0031, "noise floor (σ² = 0.0025)", fontsize=8.5, color="#59636e")
ax.set_yscale("log")
ax.set_xlabel("gradient step")
ax.set_ylabel("training MSE (log scale)")
ax.set_xlim(0, 300)
ax.legend(loc="center right")
fig.savefig(f"{FIG}/c44-lora-rank.png")

# chunk-size experiment
s = summarize(pd.read_csv("chunk_runs.csv"))
fig, axes = plt.subplots(1, 2, figsize=(7, 3.2), sharey=True)
titles = {"k=3": "Fixed k = 3 chunks", "budget": "Fixed budget = 400 words"}
for ax, setting in zip(axes, ["k=3", "budget"]):
    for off, name, label in [(-0.04, "bm25", "BM25"), (0.04, "tfidf", "TF-IDF")]:
        d = s.query("setting == @setting and retriever == @name")
        x = np.log2(d["size"]) + off
        ax.errorbar(x, d["hit_rate"], yerr=[d["hit_rate"] - d["ci_low"],
                    d["ci_high"] - d["hit_rate"]], marker="o", ms=5, lw=2,
                    capsize=3, label=label)
    ax.set_xticks(np.log2([25, 50, 100, 200, 400]), ["25", "50", "100", "200", "400"])
    ax.set_title(titles[setting])
    ax.set_xlabel("chunk size (words)")
    ax.set_ylim(0, 1.02)
axes[0].set_ylabel("evidence hit rate (95% CI)")
axes[0].legend(loc="lower right")
fig.savefig(f"{FIG}/c44-chunk-size.png")
