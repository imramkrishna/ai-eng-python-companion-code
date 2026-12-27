import matplotlib.pyplot as plt

GRAY, BLUE, ORANGE = "#59636e", "#2b59c3", "#d97706"
panels = [
    (
        "I/O-bound: 5 blocking calls of 0.5 s",
        [("sequential", 2.50, GRAY), ("threads (5)", 0.50, BLUE)],
    ),
    (
        "CPU-bound: 10 bootstrap jobs, 2 CPUs",
        [
            ("sequential", 1.92, GRAY),
            ("threads (2)", 2.19, BLUE),
            ("processes (2)", 1.15, ORANGE),
        ],
    ),
]
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.4))
for ax, (title, bars) in zip(axes, panels):
    labels = [b[0] for b in bars][::-1]
    values = [b[1] for b in bars][::-1]
    colors = [b[2] for b in bars][::-1]
    ax.barh(labels, values, color=colors, height=0.55)
    for y, v in enumerate(values):
        ax.text(v + 0.04, y, f"{v:.2f} s", va="center", fontsize=8.5, color="#1f2328")
    ax.set_title(title, fontsize=9.5, loc="left")
    ax.set_xlim(0, max(values) * 1.3)
    ax.set_xlabel("wall-clock seconds (lower is better)")
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
fig.tight_layout(w_pad=2.5)
fig.savefig("/home/claude/pybook/figures/c06-io-vs-cpu.png")
