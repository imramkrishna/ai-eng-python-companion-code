"""Next-day PM2.5 forecasting for Pulse with scikit-learn."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import TimeSeriesSplit, cross_validate
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from pulse.features import add_calendar_features

log = logging.getLogger(__name__)

UNHEALTHY_PM25 = 55.5  # first value of the EPA "Unhealthy" band (Chapter 3)
TARGET = "pm25_next"
NUMERIC = [
    "temp_mean", "humidity_mean", "rain_mm", "wind_mean",
    "pm25_mean", "pm25_lag1", "pm25_roll7", "doy_sin", "doy_cos",
]  # fmt: skip
CATEGORICAL = ["city", "season"]
FEATURES = NUMERIC + CATEGORICAL


def build_daily_frame(hourly: pd.DataFrame) -> pd.DataFrame:
    """One row per city-day: today's features plus tomorrow's mean PM2.5."""
    hourly = add_calendar_features(hourly)
    hourly["date"] = hourly["time"].dt.normalize()
    daily = (
        hourly.groupby(["city", "date"], as_index=False)
        .agg(
            temp_mean=("temperature_2m", "mean"),
            humidity_mean=("relative_humidity_2m", "mean"),
            rain_mm=("precipitation", "sum"),
            wind_mean=("wind_speed_10m", "mean"),
            pm25_mean=("pm2_5", "mean"),
            season=("season", "first"),
        )
        .sort_values(["city", "date"])
    )
    pm = daily.groupby("city")["pm25_mean"]
    daily["pm25_lag1"] = pm.shift(1)  # yesterday
    daily["pm25_roll7"] = pm.transform(lambda s: s.rolling(7, min_periods=4).mean())
    angle = 2 * np.pi * daily["date"].dt.dayofyear / 365.25
    daily["doy_sin"], daily["doy_cos"] = np.sin(angle), np.cos(angle)
    daily[TARGET] = pm.shift(-1)  # the label: tomorrow, never a feature
    return daily.sort_values(["date", "city"], ignore_index=True)


def split_by_date(
    df: pd.DataFrame, test_start: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Everything before test_start trains; everything from it on tests."""
    cut = pd.Timestamp(test_start)
    return df[df["date"] < cut], df[df["date"] >= cut]


def date_folds(dates: pd.Series, n_splits: int = 5) -> list[tuple[np.ndarray, ...]]:
    """TimeSeriesSplit over whole days, as positional (train, test) indices."""
    days = np.sort(dates.unique())
    splitter = TimeSeriesSplit(n_splits=n_splits)
    return [
        (np.flatnonzero(dates.isin(days[tr])), np.flatnonzero(dates.isin(days[te])))
        for tr, te in splitter.split(days)
    ]


def regression_metrics(y_true, y_pred) -> dict[str, float]:
    return {
        "MAE": mean_absolute_error(y_true, y_pred),
        "RMSE": root_mean_squared_error(y_true, y_pred),
        "R2": r2_score(y_true, y_pred),
    }


def make_preprocessor() -> ColumnTransformer:
    numeric = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    categorical = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    return ColumnTransformer(
        [("num", numeric, NUMERIC), ("cat", categorical, CATEGORICAL)],
        verbose_feature_names_out=False,
    )


def make_model(estimator: BaseEstimator | None = None) -> Pipeline:
    if estimator is None:  # not `estimator or ...`: see the pitfalls section
        estimator = HistGradientBoostingRegressor(
            learning_rate=0.05, max_iter=150, max_leaf_nodes=31, random_state=0
        )
    return Pipeline([("prep", make_preprocessor()), ("model", estimator)])


def train_pm25_model(df: pd.DataFrame, n_splits: int = 5) -> Pipeline:
    """Backtest on rolling date folds, then refit on every labeled day."""
    labeled = build_daily_frame(df).dropna(subset=[TARGET])
    if labeled["date"].nunique() < 60:
        raise ValueError("need at least 60 labeled days to train")
    model = make_model()
    cv = cross_validate(
        model,
        labeled[FEATURES],
        labeled[TARGET],
        cv=date_folds(labeled["date"], n_splits),
        scoring="neg_mean_absolute_error",
    )
    log.info("backtest MAE per fold: %s", np.round(-cv["test_score"], 2).tolist())
    model.fit(labeled[FEATURES], labeled[TARGET])
    model.backtest_mae_ = float(-cv["test_score"].mean())
    model.trained_through_ = labeled["date"].max()
    return model


def predict_next_day(model: Pipeline, hourly: pd.DataFrame) -> pd.DataFrame:
    """Forecast tomorrow's mean PM2.5 per city from the latest complete day."""
    daily = build_daily_frame(hourly)
    latest = daily[daily["date"] == daily["date"].max()]
    return pd.DataFrame(
        {
            "city": latest["city"].to_numpy(),
            "for_date": latest["date"].to_numpy() + pd.Timedelta(days=1),
            "pm25_forecast": model.predict(latest[FEATURES]).round(1),
        }
    )


def save_model(model: Pipeline, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {"model": model, "sklearn": sklearn.__version__, "features": FEATURES}
    joblib.dump(bundle, path)
    return path


def load_model(path: Path) -> Pipeline:
    bundle = joblib.load(path)  # only ever load files you created yourself
    if bundle["sklearn"] != sklearn.__version__:
        log.warning("model saved with scikit-learn %s, running %s",
                    bundle["sklearn"], sklearn.__version__)  # fmt: skip
    return bundle["model"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the Pulse PM2.5 model")
    parser.add_argument("csv", type=Path, help="tidy hourly readings")
    parser.add_argument("--out", type=Path, default=Path("models/pm25.joblib"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    hourly = pd.read_csv(args.csv, parse_dates=["time"])
    model = train_pm25_model(hourly)
    save_model(model, args.out)
    log.info("backtest MAE %.2f, trained through %s, saved to %s",
             model.backtest_mae_, model.trained_through_.date(), args.out)  # fmt: skip
    print(predict_next_day(load_model(args.out), hourly).to_string(index=False))


if __name__ == "__main__":
    main()
