"""Figure: BM25 term-frequency saturation for several k1 values."""

import sys

import matplotlib.pyplot as plt
import numpy as np

tf = np.arange(0, 21)
fig, ax = plt.subplots(figsize=(6.4, 3.2))
for k1 in (0.3, 1.2, 2.0, 5.0):
    ax.plot(tf, tf * (k1 + 1) / (tf + k1), marker="o", ms=3, label=f"k1 = {k1}")
ax.plot(tf, tf / 4, ls="--", color="gray", label="raw TF (scaled)")
ax.set_xlabel("term frequency in the chunk")
ax.set_ylabel("TF weight (b = 0, average length)")
ax.set_ylim(0, 6.2)
ax.legend(ncols=2)
fig.savefig(sys.argv[1], bbox_inches="tight")
