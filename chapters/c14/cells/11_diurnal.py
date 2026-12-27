diurnal = (
    df[df["season"].isin(["winter", "monsoon"])]
    .groupby(["season", "city", "hour"], observed=True)["pm2_5"]
    .mean()
)
peaks = diurnal.groupby(["season", "city"], observed=True).agg(
    peak_hour="idxmax", low_hour="idxmin", peak="max", low="min"
)
peaks["peak_hour"] = peaks["peak_hour"].str[-1]  # idxmax returns full key
peaks["low_hour"] = peaks["low_hour"].str[-1]
print(peaks.round(1))
