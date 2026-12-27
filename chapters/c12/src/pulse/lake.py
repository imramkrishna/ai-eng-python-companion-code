"""Ingestion -> transformation -> storage components for the Pulse Parquet lake.

Run:  uv run python -m pulse.lake bigdata/raw/openmeteo data/lake
"""

from __future__ import annotations

import json
import shutil
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import polars as pl

AIR = ["pm2_5", "pm10"]
AQI_EDGES = [9.0, 35.4, 55.4, 125.4, 225.4]
AQI_LABELS = ["Good", "Moderate", "USG", "Unhealthy", "Very Unhealthy", "Hazardous"]

Transform = Callable[[pl.LazyFrame], pl.LazyFrame]


class Source(Protocol):
    def read(self) -> pl.LazyFrame: ...


class Sink(Protocol):
    def write(self, frame: pl.LazyFrame) -> int: ...


# --- ingestion ---------------------------------------------------------------
def _hourly_frame(path: Path) -> pl.DataFrame:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return pl.DataFrame(payload["hourly"], infer_schema_length=None)


@dataclass(frozen=True)
class OpenMeteoRawSource:
    """Reads weather_<city>_<year>.json + air_<city>_<year>.json file pairs."""

    raw_dir: Path

    def pairs(self) -> Iterable[tuple[str, Path, Path]]:
        for weather in sorted(self.raw_dir.glob("weather_*_*.json")):
            _, city, _year = weather.stem.split("_")
            air = weather.with_name(weather.name.replace("weather_", "air_", 1))
            if not air.exists():
                raise FileNotFoundError(f"missing air-quality file for {weather.name}")
            yield city.title(), weather, air

    def read(self) -> pl.LazyFrame:
        frames = [
            _hourly_frame(weather)
            .join(_hourly_frame(air), on="time", how="left")
            .with_columns(city=pl.lit(city))
            for city, weather, air in self.pairs()
        ]
        if not frames:
            raise FileNotFoundError(f"no Open-Meteo files in {self.raw_dir}")
        return pl.concat(frames, how="diagonal_relaxed").lazy()


# --- transformation ----------------------------------------------------------
def parse_and_type(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.select(
        pl.col("time").str.to_datetime("%Y-%m-%dT%H:%M"),
        pl.col("city").cast(pl.Categorical),
        pl.col("temperature_2m", "precipitation", "wind_speed_10m").cast(pl.Float32),
        pl.col("relative_humidity_2m").cast(pl.UInt8),
        pl.col(*AIR).cast(pl.Float32),
    )


def add_aqi_category(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.with_columns(
        aqi_category=pl.col("pm2_5").bin_intervals(
            AQI_EDGES,
            labels=AQI_LABELS,
            right_closed=True,  # EPA: (9.0, 35.4]
        )
    )


def add_partition_keys(lf: pl.LazyFrame) -> pl.LazyFrame:
    return lf.with_columns(year=pl.col("time").dt.year())


DEFAULT_TRANSFORMS: list[Transform] = [
    parse_and_type,
    add_aqi_category,
    add_partition_keys,
]


# --- storage -----------------------------------------------------------------
@dataclass(frozen=True)
class PartitionedParquetSink:
    """Writes hive-style city=<name>/year=<yyyy>/ partitions, replacing old ones."""

    root: Path
    partition_by: tuple[str, ...] = ("city", "year")

    def write(self, frame: pl.LazyFrame) -> int:
        df = frame.sort("city", "time").collect()
        tmp = self.root.with_name(self.root.name + ".tmp")
        shutil.rmtree(tmp, ignore_errors=True)
        df.write_parquet(tmp, partition_by=list(self.partition_by))
        shutil.rmtree(self.root, ignore_errors=True)
        tmp.rename(self.root)  # readers never see a half-written lake
        return df.height


# --- composition -------------------------------------------------------------
@dataclass
class Pipeline:
    source: Source
    sink: Sink
    transforms: list[Transform] = field(default_factory=lambda: DEFAULT_TRANSFORMS)

    def run(self) -> int:
        frame = self.source.read()
        for step in self.transforms:
            frame = frame.pipe(step)
        return self.sink.write(frame)


def main(argv: list[str]) -> None:
    raw_dir, lake_dir = Path(argv[0]), Path(argv[1])
    start = time.perf_counter()
    rows = Pipeline(OpenMeteoRawSource(raw_dir), PartitionedParquetSink(lake_dir)).run()
    files = sorted(lake_dir.rglob("*.parquet"))
    size_mb = sum(f.stat().st_size for f in files) / 1e6
    print(
        f"wrote {rows:,} rows to {len(files)} files ({size_mb:.1f} MB) "
        f"in {time.perf_counter() - start:.1f} s"
    )


if __name__ == "__main__":
    main(sys.argv[1:])
