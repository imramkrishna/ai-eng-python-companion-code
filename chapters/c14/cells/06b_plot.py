fig, (left, right) = plt.subplots(1, 2, figsize=(7, 2.8))
left.hist(pm, bins=80)
left.set(title="PM2.5, raw", xlabel="µg/m³", ylabel="hours")
right.hist(np.log10(pm), bins=80)
right.set(title="PM2.5, log10 scale", xlabel="log10(µg/m³)")
for ax, x in [(left, 35.4), (right, np.log10(35.4))]:
    ax.axvline(x, color="0.3", linestyle="--", linewidth=1)
right.annotate(
    "35.4 (USG threshold)",
    (np.log10(35.4), 0),
    xytext=(6, 120),
    textcoords="offset points",
    fontsize=8,
)
fig.savefig(FIG_DIR / "c14-pm25-distribution.png")
