"""Stand-in for Chapter 17's pulse.etl: loads the sample CSV into `readings`."""

import argparse
from datetime import date

import pandas as pd

from pulse.config import get_settings
from pulse.db import make_engine


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pulse-etl")
    sub = parser.add_subparsers(dest="cmd", required=True)
    bf = sub.add_parser("backfill")
    bf.add_argument("--start", type=date.fromisoformat, required=True)
    bf.add_argument("--end", type=date.fromisoformat, required=True)
    args = parser.parse_args(argv)
    settings = get_settings()
    df = pd.read_csv(settings.data_dir / "pulse_hourly_2025.csv", parse_dates=["time"])
    keep = (df.time.dt.date >= args.start) & (df.time.dt.date <= args.end)
    df = df[keep]
    df.to_sql(
        "readings", make_engine(settings.database_url), if_exists="replace", index=False
    )
    print(f"pulse-etl: loaded {len(df):,} readings {args.start}..{args.end}")


if __name__ == "__main__":
    main()
