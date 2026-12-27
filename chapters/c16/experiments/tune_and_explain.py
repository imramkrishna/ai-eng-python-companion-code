"""Small grid search on rolling date folds, then permutation importance on 2025."""

import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GridSearchCV

from pulse.ml import (
    FEATURES, TARGET, build_daily_frame, date_folds, make_model,
    regression_metrics, split_by_date,
)  # fmt: skip

hourly = pd.read_csv("data/multiyear/pulse_hourly_2022_2025.csv", parse_dates=["time"])
labeled = build_daily_frame(hourly).dropna(subset=[TARGET])
train, test = split_by_date(labeled, "2025-01-01")

grid = {
    "model__learning_rate": [0.05, 0.1],
    "model__max_leaf_nodes": [15, 31],
    "model__max_iter": [150, 300],
}
search = GridSearchCV(
    make_model(), grid, cv=date_folds(train["date"]),
    scoring="neg_mean_absolute_error",
)  # fmt: skip
search.fit(train[FEATURES], train[TARGET])
for name, value in search.best_params_.items():
    print(f"best {name} = {value}")
print(f"best CV MAE: {-search.best_score_:.3f}")
best = search.best_estimator_
print("2025 test:", {k: round(v, 3) for k, v in
      regression_metrics(test[TARGET], best.predict(test[FEATURES])).items()})

result = permutation_importance(
    best, test[FEATURES], test[TARGET], scoring="neg_mean_absolute_error",
    n_repeats=10, random_state=0,
)  # fmt: skip
importance = pd.DataFrame(
    {"mae_increase": result.importances_mean, "std": result.importances_std},
    index=FEATURES,
).sort_values("mae_increase", ascending=False)
print(importance.round(3))
importance.to_csv("experiments/importance.csv")
