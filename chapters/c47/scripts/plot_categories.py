import matplotlib.pyplot as plt
import pandas as pd

order = [
    "happy",
    "multi_doc",
    "ambiguous",
    "numeric",
    "date",
    "unanswerable",
    "injection_direct",
    "injection_indirect",
    "exfiltration",
    "jailbreak",
]
rates = pd.DataFrame(
    {
        v: pd.read_json(f"results_{v}.json", orient="index")
        .groupby("category")["passed"]
        .mean()
        for v in ("naive", "guarded")
    }
)
rates = rates.loc[order[::-1]]
fig, ax = plt.subplots(figsize=(7, 4.2))
y = range(len(rates))
h = 0.38
ax.barh([i + h / 2 for i in y], rates["naive"], h, label="naive", color="#d97706")
ax.barh([i - h / 2 for i in y], rates["guarded"], h, label="guarded", color="#2b59c3")
ax.set_yticks(list(y), rates.index)
ax.set_xlim(0, 1.05)
ax.set_xlabel("Share of cases passing deterministic checks")
ax.axhline(3.5, color="#9aa5b4", lw=0.8, ls="--")
ax.text(1.04, 3.6, "adversarial", ha="right", va="bottom", fontsize=8, color="#59636e")
ax.grid(axis="y", visible=False)
ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.45))
fig.savefig("/home/claude/pybook/figures/c47-pass-by-category.png")
