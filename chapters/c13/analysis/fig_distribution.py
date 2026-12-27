"""Figure: raw vs log PM2.5 for Kathmandu, split by season."""

import matplotlib.pyplot as plt
import numpy as np

from analysis.data import load_hourly

ktm = load_hourly().query("city == 'Kathmandu'").dropna(subset=["pm2_5"])
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.5, 3.2))
ax1.hist(ktm["pm2_5"], bins=60, color="#2b59c3")
ax1.axvline(ktm["pm2_5"].mean(), color="#c2414b", label="mean")
ax1.axvline(ktm["pm2_5"].median(), color="#d97706", ls="--", label="median")
ax1.set(title="Hourly PM2.5", xlabel="µg/m³", ylabel="hours")
ax1.legend()
for season in ["monsoon", "winter"]:
    part = ktm.loc[ktm["season"] == season, "pm2_5"]
    ax2.hist(np.log(part), bins=40, alpha=0.6, label=season)
ax2.hist(np.log(ktm["pm2_5"]), bins=60, histtype="step", color="#59636e", label="all")
ax2.set(title="log(PM2.5)", xlabel="log µg/m³")
ax2.legend()
fig.savefig("/home/claude/pybook/figures/c13-pm25-distribution.png")
