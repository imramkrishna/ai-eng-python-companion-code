"""Monthly Pulse report: one function, three formats, one manifest."""

import argparse
import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine, text

from pulse.report_data import TZ, ReportData, prepare_report_data
from pulse.report_excel import write_excel
from pulse.report_html import write_html, write_pdf

log = logging.getLogger("pulse.report")  # stable name even under -m

READINGS_SQL = text(
    "SELECT time, city, temperature_2m, precipitation, pm2_5 FROM readings "
    "WHERE time >= :start AND time < :end ORDER BY city, time"
)


def load_hourly(engine: Engine, period: pd.Period) -> pd.DataFrame:
    """Read the reporting month plus the month before (for comparisons)."""
    params = {
        "start": (period - 1).start_time.to_pydatetime(),
        "end": (period + 1).start_time.to_pydatetime(),
    }
    return pd.read_sql(READINGS_SQL, engine, params=params, parse_dates=["time"])


def build_report(
    engine_or_df: Engine | pd.DataFrame, out_dir: Path, period: str
) -> dict[str, Path]:
    month = pd.Period(period, freq="M")
    if isinstance(engine_or_df, pd.DataFrame):
        hourly = engine_or_df
    else:
        hourly = load_hourly(engine_or_df, month)
    data = prepare_report_data(hourly, str(month))

    out_dir.mkdir(parents=True, exist_ok=True)
    stem = out_dir / f"pulse-aq-{month}"
    files = {"xlsx": write_excel(data, stem.with_suffix(".xlsx"))}
    files["html"] = write_html(data, stem.with_suffix(".html"))
    files["pdf"] = write_pdf(files["html"], stem.with_suffix(".pdf"))
    files["manifest"] = write_manifest(data, files, out_dir / "manifest.json")
    log.info("report %s built in %s", month, out_dir)
    return files


def write_manifest(data: ReportData, files: dict[str, Path], path: Path) -> Path:
    manifest = {
        "period": str(data.period),
        "generated_at": data.generated_at.isoformat(timespec="seconds"),
        "data_fingerprint": data.fingerprint,
        "city_days": len(data.daily),
        "highlights": data.highlights,
        "files": {
            name: {"name": p.name, "bytes": p.stat().st_size, "sha256": sha256(p)}
            for name, p in files.items()
        },
    }
    path.write_text(json.dumps(manifest, indent=2))
    return path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def previous_month() -> str:
    now = datetime.now(TZ)  # "last month" in Kathmandu, not on the server clock
    return str(pd.Period(year=now.year, month=now.month, freq="M") - 1)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pulse-report")
    parser.add_argument("--period", default=previous_month(), help="YYYY-MM")
    parser.add_argument("--csv", type=Path, help="read hourly CSV, not the DB")
    parser.add_argument("--out", type=Path, default=Path("reports/build"))
    args = parser.parse_args(argv)
    # Root at WARNING silences chatty libraries (WeasyPrint logs every step).
    logging.basicConfig(level="WARNING", format="%(levelname)s %(name)s %(message)s")
    logging.getLogger("pulse").setLevel("INFO")

    if args.csv:
        source = pd.read_csv(args.csv, parse_dates=["time"])
    else:
        from pulse.config import get_settings
        from pulse.db import make_engine

        source = make_engine(get_settings().database_url)
    for name, path in build_report(source, args.out, args.period).items():
        print(f"{name:<9}{path}  ({path.stat().st_size / 1024:,.0f} KiB)")


if __name__ == "__main__":
    main()
