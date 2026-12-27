import numpy as np
import pandas as pd
import pytest

from pulse.ml import (
    FEATURES, TARGET, build_daily_frame, date_folds, load_model,
    predict_next_day, save_model, train_pm25_model,
)  # fmt: skip


@pytest.fixture(scope="module")
def hourly() -> pd.DataFrame:
    df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
    return df[df["time"] < "2025-05-01"]  # four months keeps the test fast


def test_target_is_next_day_of_same_city(hourly):
    daily = build_daily_frame(hourly)
    ktm = daily[daily["city"] == "Kathmandu"].set_index("date")
    assert ktm.loc["2025-01-01", TARGET] == ktm.loc["2025-01-02", "pm25_mean"]
    assert ktm[TARGET].isna().iloc[-1]  # last day has no tomorrow yet


def test_date_folds_never_look_ahead(hourly):
    dates = build_daily_frame(hourly)["date"]
    for train_idx, test_idx in date_folds(dates, n_splits=4):
        assert dates.iloc[train_idx].max() < dates.iloc[test_idx].min()


def test_train_save_load_predict(hourly, tmp_path):
    model = train_pm25_model(hourly, n_splits=3)
    restored = load_model(save_model(model, tmp_path / "pm25.joblib"))
    forecast = predict_next_day(restored, hourly)
    assert list(forecast["city"]) == sorted(hourly["city"].unique())
    assert forecast["pm25_forecast"].between(0, 500).all()
    assert np.isfinite(model.backtest_mae_)
    assert set(FEATURES) <= set(build_daily_frame(hourly).columns)
