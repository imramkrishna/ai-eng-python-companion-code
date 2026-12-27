"""Is Kathmandu's air getting worse? A ten-year trend with seasonal dummies."""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

hourly = pd.read_csv(
    "bigdata/pulse_hourly_2016_2025.csv",
    parse_dates=["time"],
    usecols=["time", "city", "pm2_5"],
)
ktm = hourly[hourly["city"] == "Kathmandu"]
monthly = ktm.resample("MS", on="time")["pm2_5"].mean().to_frame().reset_index()
monthly["t"] = np.arange(len(monthly)) / 12  # time in years since Jan 2016
monthly["month"] = monthly["time"].dt.month

model = smf.ols("np.log(pm2_5) ~ t + C(month)", data=monthly).fit(
    cov_type="HAC",
    cov_kwds={"maxlags": 12},  # autocorrelation-robust SEs
)
slope = model.params["t"]
low, high = model.conf_int().loc["t"]
print(f"{len(monthly)} months, R2={model.rsquared:.3f}")
print(
    f"trend: {np.expm1(slope):+.2%} per year,"
    f" 95% CI [{np.expm1(low):+.2%}, {np.expm1(high):+.2%}], p={model.pvalues['t']:.2f}"
)
