"""Group city-days by the shape and level of their 24-hour PM2.5 curve."""

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from pulse.features import add_calendar_features

hourly = add_calendar_features(
    pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
)
hourly["date"] = hourly["time"].dt.normalize()
profiles = hourly.pivot_table(
    index=["city", "date", "season"], columns="hour", values="pm2_5"
).dropna()  # keep only days with all 24 hours
print(f"{len(profiles):,} complete city-days x {profiles.shape[1]} hours")

for k in range(2, 6):
    labels = KMeans(n_clusters=k, random_state=0).fit_predict(profiles)
    print(f"k={k}: silhouette {silhouette_score(profiles, labels):.3f}")

profiles["cluster"] = KMeans(n_clusters=3, random_state=0).fit_predict(profiles)
centroids = profiles.groupby("cluster").mean()
order = centroids.mean(axis=1).sort_values().index  # 0 = cleanest regime
names = dict(zip(order, ["clean", "moderate", "smoggy"]))
profiles["regime"] = profiles["cluster"].map(names)
season = profiles.index.get_level_values("season")
print(pd.crosstab(profiles["regime"], season, colnames=["season"]))
centroids.rename(index=names).to_csv("experiments/centroids.csv")
