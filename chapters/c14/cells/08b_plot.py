fig, ax = plt.subplots(figsize=(5.2, 4.2))
im = ax.imshow(spearman, cmap="RdBu", vmin=-1, vmax=1)
short_names = ["temp", "humidity", "precip", "wind", "pm2_5", "pm10"]
ax.set_xticks(range(6), short_names, rotation=45, ha="right")
ax.set_yticks(range(6), short_names)
for i in range(6):
    for j in range(6):
        value = spearman.iloc[i, j]
        ax.text(
            j,
            i,
            f"{value:.2f}",
            ha="center",
            va="center",
            fontsize=8,
            color="white" if abs(value) > 0.6 else "black",
        )
ax.grid(False)
ax.set_title("Spearman correlation, hourly, all cities", loc="left")
fig.colorbar(im, ax=ax, shrink=0.8)
fig.savefig(FIG_DIR / "c14-correlation.png")
