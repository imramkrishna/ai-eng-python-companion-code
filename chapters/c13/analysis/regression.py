"""OLS with the formula API: fit, diagnose, make robust, then control for season."""

import numpy as np  # noqa: F401 -- formulas call np.log
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.diagnostic import het_breuschpagan

from analysis.data import load_daily

pd.set_option("display.width", 88)
daily = load_daily()
daily["rain_share"] = daily["rain_hours"] / 24  # fraction of the day with rain
daily["week"] = daily["date"].dt.isocalendar().week.astype(int)

# 1. The naive model, in levels
naive = smf.ols(
    "pm2_5 ~ temperature + humidity + wind + rain_mm + C(city)", data=daily
).fit()
print(naive.summary(slim=True))

# 2. Diagnostics: is the residual variance constant?
lm, lm_p, _, _ = het_breuschpagan(naive.resid, naive.model.exog)
print(f"\nBreusch-Pagan LM={lm:.0f}, p={lm_p:.3g}")
robust = naive.get_robustcov_results(cov_type="HC3")
se = pd.DataFrame({"classic": naive.bse, "HC3": robust.bse}, index=naive.params.index)
print(se.loc[["temperature", "wind", "rain_mm"]].round(3))

# 3. Log-linear models with increasingly fine seasonal controls
base = "np.log(pm2_5) ~ temperature + humidity + wind + rain_share"
rows = {}
for label, controls in [
    ("city", " + C(city)"),
    ("city x month", " + C(city) * C(month)"),
    ("city x week", " + C(city) * C(week)"),
]:
    fit = smf.ols(base + controls, data=daily).fit(cov_type="HC3")
    rows[label] = {
        "temp": fit.params["temperature"],
        "temp_p": fit.pvalues["temperature"],
        "rain_share": fit.params["rain_share"],
        "R2": fit.rsquared,
    }
print("\n", pd.DataFrame(rows).T.round(4), sep="")
