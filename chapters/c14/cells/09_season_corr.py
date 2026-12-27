within = (
    df.groupby("season", observed=True)[NUMERIC]
    .corr(method="spearman")["pm2_5"]
    .unstack()
    .drop(columns=["pm2_5", "pm10"])
)
print(within.round(2))
