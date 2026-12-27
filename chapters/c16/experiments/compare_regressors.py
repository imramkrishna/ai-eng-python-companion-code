"""Backtest four regressors on 2022-2024, then score them once on 2025."""

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.model_selection import cross_validate

from pulse.ml import (
    FEATURES, TARGET, build_daily_frame, date_folds, make_model,
    regression_metrics, split_by_date,
)  # fmt: skip

hourly = pd.read_csv("data/multiyear/pulse_hourly_2022_2025.csv", parse_dates=["time"])
labeled = build_daily_frame(hourly).dropna(subset=[TARGET])
train, test = split_by_date(labeled, "2025-01-01")
folds = date_folds(train["date"], n_splits=5)

candidates = {
    "linear": LinearRegression(),
    "ridge": Ridge(alpha=10.0),
    "random forest": RandomForestRegressor(
        n_estimators=200, min_samples_leaf=3, max_features=0.5, n_jobs=-1,
        random_state=0,
    ),
    "hist GBM": HistGradientBoostingRegressor(random_state=0),
}
rows = []
for name, estimator in candidates.items():
    model = make_model(estimator)
    cv = cross_validate(
        model, train[FEATURES], train[TARGET], cv=folds,
        scoring="neg_mean_absolute_error",
    )  # fmt: skip
    model.fit(train[FEATURES], train[TARGET])
    test_scores = regression_metrics(test[TARGET], model.predict(test[FEATURES]))
    rows.append({"model": name, "cv_MAE": -cv["test_score"].mean(),
                 "cv_MAE_std": cv["test_score"].std(), **test_scores})  # fmt: skip
print(pd.DataFrame(rows).set_index("model").round(3))
