"""Plot 2025 Kathmandu forecasts against what actually happened."""

import matplotlib.pyplot as plt
import pandas as pd

from pulse.ml import FEATURES, TARGET, build_daily_frame, make_model, split_by_date

hourly = pd.read_csv("data/multiyear/pulse_hourly_2022_2025.csv", parse_dates=["time"])
labeled = build_daily_frame(hourly).dropna(subset=[TARGET])
train, test = split_by_date(labeled, "2025-01-01")
model = make_model().fit(train[FEATURES], train[TARGET])

ktm = test[test["city"] == "Kathmandu"].assign(
    forecast=lambda d: model.predict(d[FEATURES]),
    target_date=lambda d: d["date"] + pd.Timedelta(days=1),
)
window = ktm[ktm["target_date"] >= "2025-10-15"]
fig, ax = plt.subplots()
ax.plot(window["target_date"], window[TARGET], color="0.2", lw=1.6, label="actual")
ax.plot(window["target_date"], window["pm25_mean"], ls="--", lw=1,
        label="persistence (today)")  # fmt: skip
ax.plot(window["target_date"], window["forecast"], lw=1.4, label="gradient boosting")
ax.axhline(55.5, color="#c2414b", lw=0.8, ls=":")
ax.text(window["target_date"].iloc[2], 57.5, "Unhealthy from 55.5", color="#c2414b")
ax.set(ylabel="Daily mean PM2.5 (µg/m³)", title="Kathmandu, next-day forecasts")
ax.legend(loc="upper left")
fig.savefig("/home/claude/pybook/figures/c16-forecast.png")
