import matplotlib.pyplot as plt
import pandas as pd

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
s = df[df["city"] == "Kathmandu"].set_index("time")["pm2_5"]
s = s.loc["2025-01-01":"2025-01-21"]
roll = s.rolling("24h", min_periods=18).mean()
daily = s.resample("D").mean()

fig, ax = plt.subplots(figsize=(7, 3.4))
ax.plot(s.index, s, color="#9aa5b4", lw=0.8, label="hourly")
ax.plot(roll.index, roll, color="#2b59c3", lw=2, label="rolling 24 h mean")
ax.step(
    daily.index,
    daily,
    where="post",
    color="#d97706",
    lw=2,
    label="daily mean (resample)",
)
ax.set_ylabel("PM2.5 (µg/m³)")
ax.set_title("Kathmandu, January 2025", loc="left")
ax.legend(loc="upper left", ncols=3)
ax.set_ylim(0, s.max() * 1.18)
fig.autofmt_xdate()
fig.savefig("/home/claude/pybook/figures/c11-resample-rolling.png")
