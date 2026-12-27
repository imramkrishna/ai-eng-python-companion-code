import pandas as pd

from pulse.features import add_calendar_features

pd.set_option("display.width", 88)
df = add_calendar_features(
    pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
)
pm = df["pm2_5"]


def iqr_flags(s: pd.Series, k: float = 1.5) -> pd.Series:
    q1, q3 = s.quantile([0.25, 0.75])
    return (s < q1 - k * (q3 - q1)) | (s > q3 + k * (q3 - q1))


def zscore_flags(s: pd.Series, z: float = 3.0) -> pd.Series:
    return ((s - s.mean()) / s.std()).abs() > z


flags = pd.DataFrame(
    {
        "iqr_global": iqr_flags(pm),
        "z_global": zscore_flags(pm),
        "iqr_city_season": pm.groupby(
            [df["city"], df["season"]], observed=True
        ).transform(iqr_flags),
    }
)
print(flags.sum().to_string())
print(flags["iqr_global"].groupby(df["season"], observed=True).sum().to_string())
