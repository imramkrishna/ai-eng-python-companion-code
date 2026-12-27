import matplotlib.pyplot as plt

# representative best-of-run timings (ms) from bench/vectorize.py
results = {
    "iterrows loop": 31_535,
    "DataFrame.apply(axis=1)": 5_523,
    "zip over lists": 202,
    "NumPy vectorized": 6.5,
}
fig, ax = plt.subplots(figsize=(7, 2.6))
bars = ax.barh(list(results), list(results.values()), color="#2b59c3")
ax.set_xscale("log")
ax.invert_yaxis()
ax.set_xlabel("milliseconds for 438,360 rows (log scale, lower is better)")
ax.set_title("Dew point for ten years of Pulse data")
for bar, ms in zip(bars, results.values()):
    ax.text(ms * 1.15, bar.get_y() + bar.get_height() / 2, f"{ms:,.1f} ms",
            va="center", fontsize=9)
ax.set_xlim(1, 200_000)
ax.grid(axis="y", visible=False)
fig.savefig("/home/claude/pybook/figures/c12-vectorize.png")
