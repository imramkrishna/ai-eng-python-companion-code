"""Chi-square independence, one-way ANOVA and multiple-testing correction."""

import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.oneway import anova_oneway

from analysis.data import load_daily
from pulse.aqi import pm25_category

pd.set_option("display.width", 88)
daily = load_daily()
# merge the single "Very Unhealthy" day: near-empty columns break chi-square
SHORT = {"Unhealthy for Sensitive Groups": "USG", "Very Unhealthy": "Unhealthy"}
daily["aqi"] = daily["pm2_5"].map(pm25_category).replace(SHORT)

# 1. Chi-square test of independence: AQI category x season
table = pd.crosstab(daily["season"], daily["aqi"])
table = table[["Good", "Moderate", "USG", "Unhealthy"]]  # severity order
print(table, "\n")
chi = stats.chi2_contingency(table)
v = stats.contingency.association(table, method="cramer")
print(f"chi2={chi.statistic:.0f} dof={chi.dof} p={chi.pvalue:.3g} Cramer's V={v:.2f}")
print(f"smallest expected count: {chi.expected_freq.min():.1f}\n")

# 2. One-way ANOVA: winter daily PM2.5 across the five cities
winter = daily[daily["season"] == "winter"]
groups = [g["pm2_5"].to_numpy() for _, g in winter.groupby("city")]
classic = stats.f_oneway(*groups)
welch = anova_oneway(groups, use_var="unequal")
kw = stats.kruskal(*groups)
print(f"classic F={classic.statistic:.1f} p={classic.pvalue:.3g}")
print(f"Welch F={welch.statistic:.1f} p={welch.pvalue:.3g}")
print(f"Kruskal-Wallis H={kw.statistic:.1f} p={kw.pvalue:.3g}")
sd = winter.groupby("city")["pm2_5"].std()
print(f"std ratio largest/smallest: {sd.max() / sd.min():.1f}\n")

# 3. Sixty tests of a true null: Saturdays vs other days, per city and month
rows = []
for (city, month), g in daily.groupby(["city", "month"]):
    sat = g["date"].dt.dayofweek == 5  # Saturday, Nepal's weekly holiday
    p = stats.ttest_ind(
        g.loc[sat, "pm2_5"], g.loc[~sat, "pm2_5"], equal_var=False
    ).pvalue
    rows.append({"city": city, "month": month, "p": p})
tests = pd.DataFrame(rows)
for method in ["holm", "fdr_bh"]:
    reject, p_adj, _, _ = multipletests(tests["p"], alpha=0.05, method=method)
    tests[method] = p_adj
print(f"{len(tests)} tests, raw p < 0.05: {(tests['p'] < 0.05).sum()}")
print(tests.nsmallest(3, "p").round(3).to_string(index=False))
print(
    f"significant after Holm: {(tests['holm'] < 0.05).sum()},"
    f" after BH: {(tests['fdr_bh'] < 0.05).sum()}"
)
