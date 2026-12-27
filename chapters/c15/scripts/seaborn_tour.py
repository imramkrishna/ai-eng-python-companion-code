"""Distributions and relationships with seaborn's tidy-data interface."""

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from pulse.features import add_calendar_features
from pulse.viz import CITY_COLORS, daily_means

SEASONS = ["winter", "pre-monsoon", "monsoon", "post-monsoon"]
hourly = add_calendar_features(
    pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
)

# Axes-level functions draw into an Axes you own, so they compose with subplots.
fig, (ax_box, ax_violin) = plt.subplots(1, 2, figsize=(7.4, 3.0), sharey=True,
                                        layout="constrained")
sns.boxplot(hourly, x="season", y="pm2_5", order=SEASONS, color="#2b59c3",
            fliersize=1, linewidth=0.8, ax=ax_box)
sns.violinplot(hourly[hourly["city"].isin(["Kathmandu", "Pokhara"])],
               x="season", y="pm2_5", hue="city", order=SEASONS, split=True,
               inner="quart", cut=0, palette=CITY_COLORS, linewidth=0.6,
               ax=ax_violin)
ax_box.set(title="All cities, hourly", xlabel="", ylabel="PM2.5 (µg/m³)")
ax_violin.set(title="Kathmandu vs Pokhara", xlabel="")
ax_violin.legend(title="", loc="upper right")
for ax in (ax_box, ax_violin):
    ax.tick_params(axis="x", labelsize=8)
fig.savefig("reports/figures/season-dist.png")

# Figure-level functions build their own Figure: here a grid of every pair.
daily = daily_means(hourly).dropna()
grid = sns.pairplot(
    daily,
    vars=["pm2_5", "temperature_2m", "precipitation", "wind_speed_10m"],
    hue="season",
    hue_order=SEASONS,
    palette=["#2b59c3", "#d97706", "#00a888", "#c2414b"],
    plot_kws={"s": 6, "alpha": 0.5, "linewidth": 0},
    height=1.55,
)
grid.figure.savefig("reports/figures/pairplot.png")
print(type(fig).__name__, type(grid).__name__, grid.axes.shape)
print(daily.groupby("season")[["pm2_5", "precipitation"]].corr().round(2)
      .xs("pm2_5", level=1)["precipitation"].reindex(SEASONS).to_string())
