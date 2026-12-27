hourly = df.set_index("time").groupby("city")["pm2_5"].resample("D")
daily = pd.DataFrame({"pm2_5": hourly.mean(), "n_hours": hourly.count()})
daily = daily.reset_index()
daily.loc[daily["n_hours"] < 18, "pm2_5"] = np.nan  # 75 % completeness rule

labels = [label for _, label in PM25_BREAKPOINTS]
daily["aqi"] = (
    daily["pm2_5"]
    .dropna()
    .map(pm25_category)
    .astype(pd.CategoricalDtype(labels, ordered=True))
)
days = pd.crosstab(daily["city"], daily["aqi"], dropna=False)
days["invalid"] = daily["aqi"].isna().groupby(daily["city"]).sum()
short = {"Unhealthy for Sensitive Groups": "USG", "Very Unhealthy": "V.Unh."}
print(days.rename(columns=short))
