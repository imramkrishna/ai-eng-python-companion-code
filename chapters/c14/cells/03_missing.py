def gap_runs(s: pd.Series) -> pd.Series:
    """Lengths of consecutive runs of missing values in an ordered series."""
    isna = s.isna()
    run_id = isna.ne(isna.shift()).cumsum()  # new id whenever the state flips
    lengths = isna.groupby(run_id).sum()  # runs of present values sum to 0
    return lengths[lengths > 0]


print(df[NUMERIC].isna().groupby(df["city"]).sum().loc[:, lambda t: t.any()])
for col in ["pm2_5", "temperature_2m"]:
    runs = df.groupby("city")[col].apply(gap_runs)
    table = runs.groupby(level="city").agg(["count", "median", "max"])
    print(f"\ngap runs in {col} (hours)\n{table}")
