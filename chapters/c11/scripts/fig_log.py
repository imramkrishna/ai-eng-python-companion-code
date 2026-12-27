import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

pm = pd.read_csv("data/pulse_hourly_2025.csv")["pm2_5"].dropna()
fig, axes = plt.subplots(1, 2, figsize=(7, 2.8))
axes[0].hist(pm, bins=60, color="#2b59c3")
axes[0].set(xlabel="µg/m³", ylabel="hours")
axes[0].set_title("pm2_5 (skew 1.58)", loc="left")
axes[1].hist(np.log1p(pm), bins=60, color="#2b59c3")
axes[1].set(xlabel="log(1 + µg/m³)")
axes[1].set_title("log1p(pm2_5) (skew 0.38)", loc="left")
fig.savefig("/home/claude/pybook/figures/c11-log-transform.png")
