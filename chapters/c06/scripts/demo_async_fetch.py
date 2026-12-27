import asyncio
import logging
import time
from datetime import date
from pathlib import Path

import pandas as pd

from fake_openmeteo import make_transport
from pulse.async_fetch import fetch_all, make_client
from pulse.models import City

stations = pd.read_excel("data/raw/stations.xlsx", sheet_name="stations")
CITIES = [
    City(row.city, row.province, row.latitude, row.longitude, row.elevation_m)
    for row in stations.itertuples()
]
RAW = Path("data/raw/openmeteo")


async def main() -> None:
    for limit in (1, 5):
        transport = make_transport(RAW, fail_once={"air:28.2096"})
        async with make_client(transport=transport) as client:
            start = time.perf_counter()
            df = await fetch_all(
                CITIES,
                date(2025, 1, 1),
                date(2025, 1, 7),
                client=client,
                max_concurrency=limit,
            )
        print(f"max_concurrency={limit}: {time.perf_counter() - start:.2f} s")
    print(df.shape)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    asyncio.run(main())
