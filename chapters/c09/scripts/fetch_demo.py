import sys
import textwrap
from datetime import date
from pathlib import Path

import httpx
import pandas as pd

sys.path.insert(0, "tests")
from fake_openmeteo import FakeOpenMeteo  # noqa: E402

from pulse.errors import SourceError
from pulse.sources import OpenMeteoAPISource

pd.set_option("display.width", 88)
fake = FakeOpenMeteo(Path("data/raw/openmeteo"))
with httpx.Client(transport=httpx.MockTransport(fake)) as client:
    source = OpenMeteoAPISource(client)
    df = source.fetch("Pokhara", date(2025, 7, 21), date(2025, 7, 22))

    print(textwrap.fill(str(fake.requests[0].url), 86))
    print(df.shape)
    cols = ["time", "city", "temperature_2m", "precipitation", "pm2_5"]
    print(df.loc[18:22, cols].to_string(index=False))

    try:
        source.fetch("Pokhara", date(2024, 12, 31), date(2025, 1, 1))
    except SourceError as exc:
        print(textwrap.fill(f"SourceError: {exc}", 86))
        print(f"caused by: {type(exc.__cause__).__name__}")
