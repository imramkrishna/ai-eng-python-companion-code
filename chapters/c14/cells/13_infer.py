monsoon = df[(df["season"] == "monsoon") & df["pm2_5"].notna()]
wet = monsoon.loc[monsoon["precipitation"] > 0, "pm2_5"]
dry = monsoon.loc[monsoon["precipitation"] == 0, "pm2_5"]
u = stats.mannwhitneyu(dry, wet)
print(f"monsoon hours: wet n={len(wet)}, dry n={len(dry)}")
print(f"median dry {dry.median():.1f} vs wet {wet.median():.1f} µg/m³")
print(
    f"P(dry hour > wet hour) = {u.statistic / (len(dry) * len(wet)):.2f}, "
    f"p = {u.pvalue:.1e}"
)
