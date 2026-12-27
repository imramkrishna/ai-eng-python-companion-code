import matplotlib.pyplot as plt
import pandas as pd

from pulse.analysis import load_hourly, monthly_pm25

monthly = monthly_pm25(load_hourly("data/pulse_hourly_2025.csv"))
wide = monthly.drop(index="All", columns="All")
wide.index = wide.index.astype(int)
ax = wide.plot(marker="o", markersize=3)
ax.axhline(35.4, color="#59636e", linestyle="--", linewidth=0.8)
ax.annotate("Moderate upper limit (35.4)", (6.2, 38), fontsize=8, color="#59636e")
ax.set(xlabel=None, ylabel="Mean PM2.5 (µg/m³)", xticks=range(1, 13),
       title="Winter smog, monsoon wash-out")
ax.legend(title=None, ncols=5, loc="upper center")
ax.set_ylim(0, 150)
ax.set_yticks(range(0, 121, 20))
ax.set_xticklabels(["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"])
ax.figure.savefig("/home/claude/pybook/figures/c10-monthly-pm25.png")
