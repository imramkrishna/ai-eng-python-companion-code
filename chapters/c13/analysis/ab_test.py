"""A/B test of two prompt variants as a comparison of proportions."""

import numpy as np
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    proportion_effectsize,
    proportions_ztest,
)

# Independent design: each variant answered its own 400 random user questions
correct = np.array([341, 312])  # variant B (new prompt), variant A (current)
asked = np.array([400, 400])
z, p = proportions_ztest(correct, asked)
low, high = confint_proportions_2indep(correct[0], asked[0], correct[1], asked[1])
print(f"accuracy B={correct[0] / asked[0]:.1%} A={correct[1] / asked[1]:.1%}")
print(f"z={z:.2f} p={p:.4f}  difference 95% CI [{low:+.1%}, {high:+.1%}]")

# How many questions per variant to detect 78% -> 83% with 80% power?
h = proportion_effectsize(0.83, 0.78)
n = NormalIndPower().solve_power(effect_size=h, alpha=0.05, power=0.8)
print(f"Cohen's h={h:.3f}, questions needed per variant: {np.ceil(n):.0f}")

# Paired design: both variants answer the SAME 400 questions
# rows: B right, B wrong; columns: A right, A wrong
table = np.array([[290, 51], [22, 37]])
result = mcnemar(table, exact=True)
print(f"McNemar (paired): discordant 51 vs 22, p={result.pvalue:.4f}")
