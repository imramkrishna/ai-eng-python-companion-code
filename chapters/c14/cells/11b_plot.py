fig, axes = plt.subplots(1, 2, figsize=(7, 3))
for ax, season in zip(axes, ["winter", "monsoon"], strict=True):
    for city in CITIES:
        profile = diurnal[season][city]  # Series indexed by hour
        ax.plot(profile.index, profile.values, label=city, color=COLORS[city])
    ax.set(title=season, xlabel="hour of day", xticks=range(0, 24, 3))
axes[0].set_ylabel("mean PM2.5 (µg/m³)")
fig.legend(
    *axes[0].get_legend_handles_labels(),
    loc="lower center",
    ncol=5,
    bbox_to_anchor=(0.5, -0.17),
    fontsize=8,
)
fig.savefig(FIG_DIR / "c14-diurnal-cycle.png")
