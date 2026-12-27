import pandas as pd

pd.set_option("display.width", 88)

df = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])


def gap_lengths(s: pd.Series) -> pd.Series:
    """Length in rows of every run of consecutive missing values."""
    missing = s.isna()
    run_id = missing.ne(missing.shift()).cumsum()  # new id at every flip
    return missing.groupby(run_id).sum().loc[lambda n: n > 0]


print(df.isna().sum().loc[lambda n: n > 0])
for col in ["temperature_2m", "pm2_5"]:
    gaps = df.groupby("city")[col].apply(gap_lengths)
    print(
        f"{col}: {len(gaps)} gaps, length min={gaps.min()} "
        f"median={gaps.median():.0f} max={gaps.max()} hours"
    )
