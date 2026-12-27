"""Four basic chart types on one figure, using the object-oriented API."""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
ktm = df[df["city"] == "Kathmandu"].set_index("time")
daily = ktm["pm2_5"].resample("D").mean()
by_city = df.groupby("city")["pm2_5"].mean().sort_values()

fig, axs = plt.subplots(2, 2, figsize=(7, 5), layout="constrained")
ax_line, ax_bar, ax_hist, ax_scatter = axs.flat

# 1. Line: change over time. NaN days leave a visible gap instead of a fake line.
ax_line.plot(daily.index, daily.to_numpy(), lw=1)
ax_line.set(title="Kathmandu, daily PM2.5", ylabel="µg/m³")
ax_line.xaxis.set_major_formatter(mdates.DateFormatter("%b"))

# 2. Bar: compare magnitudes. Horizontal bars keep city names readable.
ax_bar.barh(by_city.index, by_city.to_numpy())
ax_bar.set(title="Annual mean PM2.5", xlabel="µg/m³")
ax_bar.set_axisbelow(True)  # gridlines behind the bars, not across them

# 3. Histogram: the shape of one variable's distribution.
ax_hist.hist(ktm["pm2_5"].dropna(), bins=40)
ax_hist.set(title="Hourly PM2.5 distribution", xlabel="µg/m³", ylabel="hours")

# 4. Scatter: the relationship between two variables.
ax_scatter.scatter(ktm["temperature_2m"], ktm["pm2_5"], s=2, alpha=0.25)
ax_scatter.set(title="Temperature vs PM2.5", xlabel="°C", ylabel="µg/m³")

Path("reports/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("reports/figures/basics.png", dpi=200)
print(type(fig).__name__, len(fig.axes), "axes;", len(ax_line.lines), "line")
