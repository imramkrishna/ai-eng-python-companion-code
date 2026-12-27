share = (
    df[["pm2_5", "temperature_2m"]]
    .isna()
    .groupby([df["city"], df["time"].dt.dayofyear])
    .mean()
)
fig, axes = plt.subplots(2, 1, figsize=(7, 3.8), sharex=True)
fig.subplots_adjust(hspace=0.45)
for ax, col in zip(axes, ["pm2_5", "temperature_2m"], strict=True):
    grid = share[col].unstack("time")  # city x day-of-year
    im = ax.imshow(
        grid, aspect="auto", cmap="Blues", vmin=0, vmax=1, interpolation="nearest"
    )
    ax.set_yticks(range(len(grid)), grid.index)
    ax.set_title(f"{col}: share of hours missing per day", loc="left")
    ax.grid(False)
axes[1].set_xlabel("day of year (2025)")
fig.colorbar(im, ax=axes, shrink=0.8, label="share missing")
fig.savefig(FIG_DIR / "c14-missing-map.png")
