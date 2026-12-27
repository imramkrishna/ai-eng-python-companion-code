monthly = df.pivot_table(index="city", columns="month", values="pm2_5", aggfunc="mean")
print(monthly.round().astype(int))
ratio = monthly[[12, 1, 2]].mean(axis=1) / monthly[[6, 7, 8, 9]].mean(axis=1)
print(ratio.round(1).rename("winter/monsoon").to_frame().T)

fig, ax = plt.subplots(figsize=(7, 3.2))
for city in CITIES:
    row = monthly.loc[city]
    ax.plot(row.index, row.values, marker="o", markersize=3, color=COLORS[city])
    ax.text(12.2, row[12], city, va="center", fontsize=8, color=COLORS[city])
ax.axhline(35.4, color="0.4", linestyle="--", linewidth=1)
ax.text(4.3, 37, "USG threshold (24-h)", fontsize=8, color="0.3")
ax.set(
    xticks=range(1, 13),
    xlim=(0.7, 13.6),
    xlabel="month",
    ylabel="mean PM2.5 (µg/m³)",
    title="Seasonal profile of PM2.5",
)
fig.savefig(FIG_DIR / "c14-seasonal-profile.png")
