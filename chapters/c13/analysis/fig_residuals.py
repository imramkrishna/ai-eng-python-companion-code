"""Figure: residual diagnostics for the naive and seasonal models."""

import matplotlib.pyplot as plt
import numpy as np  # noqa: F401 -- formulas call np.log
import statsmodels.formula.api as smf
from scipy import stats

from analysis.data import load_daily

daily = load_daily()
naive = smf.ols(
    "pm2_5 ~ temperature + humidity + wind + rain_mm + C(city)", data=daily
).fit()
seasonal = smf.ols(
    "np.log(pm2_5) ~ temperature + humidity + wind + I(rain_hours / 24)"
    " + C(city) * C(month)",
    data=daily,
).fit()

fig, axes = plt.subplots(1, 3, figsize=(8, 2.9))
axes[0].scatter(naive.fittedvalues, naive.resid, s=4, alpha=0.4)
axes[0].axhline(0, color="#c2414b")
axes[0].set(title="Naive: resid vs fitted", xlabel="fitted µg/m³", ylabel="residual")
stats.probplot(naive.resid, dist="norm", plot=axes[1])
axes[1].set(title="Naive: normal Q-Q")
axes[2].scatter(seasonal.fittedvalues, seasonal.resid, s=4, alpha=0.4, color="#0f766e")
axes[2].axhline(0, color="#c2414b")
axes[2].set(title="Seasonal log model", xlabel="fitted log µg/m³")
fig.tight_layout()
fig.savefig("/home/claude/pybook/figures/c13-residuals.png")
