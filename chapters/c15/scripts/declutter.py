"""The same data twice: library defaults vs a chart that tells one story."""

import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
monthly = df.pivot_table(index=df["time"].dt.month, columns="city", values="pm2_5")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def cluttered(ax: plt.Axes) -> None:
    colors = plt.cm.jet([i / 4 for i in range(5)])  # rainbow: no order, no meaning
    for color, city in zip(colors, monthly.columns):
        ax.plot(monthly.index, monthly[city], marker="o", color=color, label=city)
    ax.grid(True, color="black", linestyle="--", linewidth=0.8)
    ax.legend(frameon=True, title="city")
    ax.set(title="pm2_5 by month", ylabel="pm2_5", ylim=(0, 300))


def storytelling(ax: plt.Axes, focus: str = "Biratnagar") -> None:
    for city in monthly.columns:  # context first, in gray
        if city != focus:
            ax.plot(monthly.index, monthly[city], color="#b8c0cc", lw=1)
    ax.plot(monthly.index, monthly[focus], color="#c2414b", lw=2.4)
    ax.axhspan(0, 35.4, color="#e8eef8", zorder=0)  # the "acceptable" zone
    ax.text(6.5, 30, "EPA Good + Moderate", ha="center", fontsize=8,
            color="#2b59c3")
    peak = monthly[focus].idxmax()
    ax.annotate(f"{focus}: {monthly[focus].max():.0f} µg/m³\nin {MONTHS[peak - 1]}",
                xy=(peak, monthly[focus].max()), xytext=(3.2, 105),
                arrowprops={"arrowstyle": "-", "color": "#59636e"}, fontsize=8)
    ax.set_xticks(range(1, 13, 2), MONTHS[::2])
    ax.set(ylim=(0, 125), ylabel="PM2.5 (µg/m³)")
    months_over = int((monthly[focus] > 35.4).sum())
    ax.set_title(f"{focus} spends {months_over} months above the limit", loc="left")
    ax.grid(axis="x", visible=False)


fig, (left, right) = plt.subplots(1, 2, figsize=(7.4, 3.2), layout="constrained")
cluttered(left)
storytelling(right)
fig.savefig("reports/figures/declutter.png")
print((monthly > 35.4).sum().to_string())
