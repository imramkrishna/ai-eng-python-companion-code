"""Figure: per-call latency distribution for each benchmarked model."""

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_json("results/bench.jsonl", lines=True)
order = df.groupby("model")["total_s"].median().sort_values().index.tolist()
fig, ax = plt.subplots(figsize=(7, 3.2))
data_ttft = [df.loc[df.model == m, "ttft_s"] for m in order]
data_total = [df.loc[df.model == m, "total_s"] for m in order]
pos = range(len(order))
ax.boxplot(
    data_ttft,
    positions=[p - 0.18 for p in pos],
    widths=0.3,
    orientation="horizontal",
    patch_artist=True,
    boxprops=dict(facecolor="#2b59c3", alpha=0.35),
    medianprops=dict(color="#2b59c3"),
    showfliers=False,
)
ax.boxplot(
    data_total,
    positions=[p + 0.18 for p in pos],
    widths=0.3,
    orientation="horizontal",
    patch_artist=True,
    boxprops=dict(facecolor="#d97706", alpha=0.35),
    medianprops=dict(color="#d97706"),
    showfliers=False,
)
ax.set_yticks(list(pos), order)
ax.set_xlabel("seconds (simulated providers)")
ax.plot([], [], color="#2b59c3", lw=6, alpha=0.5, label="time to first token")
ax.plot([], [], color="#d97706", lw=6, alpha=0.5, label="total latency")
ax.legend(loc="lower right")
ax.set_title("Latency per call, 60 calls per model (fake server)")
fig.savefig("/home/claude/pybook/figures/c50-latency.png")
