"""How wide is a 95% interval for a pass rate, as the golden set grows?"""

import matplotlib.pyplot as plt
import numpy as np

sizes = np.array([10, 20, 30, 50, 100, 200, 400, 1000])
fig, ax = plt.subplots(figsize=(7, 3.6))
for rate in (0.9, 0.8, 0.7):
    half_width = 1.96 * np.sqrt(rate * (1 - rate) / sizes) * 100  # in points
    ax.plot(sizes, half_width, marker="o", label=f"pass rate {rate:.0%}")
    print(f"{rate:.0%}:", " ".join(f"{n}->{w:.1f}" for n, w in zip(sizes, half_width)))
ax.set_xscale("log")
ax.set_xticks(sizes, [str(n) for n in sizes])
ax.set_xlabel("questions in the golden set")
ax.set_ylabel("95% CI half-width (points)")
ax.axhline(5, color="grey", linestyle="--", linewidth=1)
ax.legend()
fig.savefig("/home/claude/pybook/figures/c35-ci-width.png", dpi=200)
