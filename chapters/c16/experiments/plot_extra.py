import matplotlib.pyplot as plt
import pandas as pd

imp = pd.read_csv("experiments/importance.csv", index_col=0).iloc[::-1]
fig, ax = plt.subplots(figsize=(7, 3.2))
ax.barh(imp.index, imp["mae_increase"], xerr=imp["std"], color="#2b59c3")
ax.set(xlabel="Increase in test MAE when the feature is shuffled (µg/m³)",
       title="Permutation importance, tuned gradient boosting (2025 test set)")
ax.grid(axis="y", visible=False)
fig.savefig("/home/claude/pybook/figures/c16-importance.png")

cen = pd.read_csv("experiments/centroids.csv", index_col=0)
fig, ax = plt.subplots(figsize=(7, 3.2))
colors = {"clean": "#0f766e", "moderate": "#d97706", "smoggy": "#c2414b"}
for name in ["smoggy", "moderate", "clean"]:
    ax.plot(range(24), cen.loc[name].to_numpy(), lw=2, color=colors[name], label=name)
ax.set(xlabel="Hour of day (Asia/Kathmandu)", ylabel="PM2.5 (µg/m³)",
       title="KMeans centroids: three daily pollution regimes", xticks=range(0, 24, 3))
ax.legend(loc="center left", bbox_to_anchor=(1.0, 0.5))
fig.savefig("/home/claude/pybook/figures/c16-regimes.png")
