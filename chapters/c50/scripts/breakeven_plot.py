"""Figure: monthly cost against volume for the break-even options."""

import matplotlib.pyplot as plt
import numpy as np

from scripts.breakeven import apis, local, work

volumes = np.linspace(1_000, 3_000_000, 600)
fig, ax = plt.subplots(figsize=(7, 3.4))
for api in apis:
    ax.plot(volumes / 1e3, volumes * api.per_request(work), lw=2, label=api.name)
ax.plot(
    volumes / 1e3,
    [local.monthly_cost(int(v)) for v in volumes],
    lw=2,
    label=local.name,
)
ax.set_xlabel("requests per month (thousands)")
ax.set_ylabel("USD per month")
ax.set_ylim(0, 3_000)
ax.set_xlim(0, 3_000)
ax.legend(loc="upper center")
ax.set_title("Monthly cost: per-token APIs vs a self-hosted server")
fig.savefig("/home/claude/pybook/figures/c50-breakeven.png")
