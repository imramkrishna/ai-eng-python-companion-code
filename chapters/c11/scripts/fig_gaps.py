import matplotlib.pyplot as plt
import pandas as pd

from pulse.clean import interpolate_short_gaps

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
ktm = df[df["city"] == "Kathmandu"].reset_index(drop=True)
naive = ktm["pm2_5"].interpolate(limit=3)
aware = interpolate_short_gaps(max_hours=3)(ktm)["pm2_5"]
win = ktm["time"].between("2025-11-01 18:00", "2025-11-04 12:00")
t, obs = ktm.loc[win, "time"], ktm.loc[win, "pm2_5"]

fig, axes = plt.subplots(2, 1, sharex=True, sharey=True, figsize=(7, 4.2))
for ax, filled, title in [
    (axes[0], naive, "interpolate(limit=3): fills 3 h into a 40 h outage"),
    (axes[1], aware, "interpolate_short_gaps(max_hours=3): leaves it missing"),
]:
    invented = filled[win].where(obs.isna())
    ax.plot(t, obs, color="#2b59c3", lw=1.4, label="observed")
    ax.plot(t, invented, color="#d97706", lw=0, marker="o", ms=5, label="interpolated")
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_ylabel("PM2.5 (µg/m³)")
axes[0].legend(loc="upper center")
fig.autofmt_xdate()
fig.savefig("/home/claude/pybook/figures/c11-gap-fill.png")
