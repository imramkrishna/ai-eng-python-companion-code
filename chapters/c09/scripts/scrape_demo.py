import io
import textwrap

import pandas as pd
import requests

from pulse.errors import SourceError
from pulse.scrape import allowed_by_robots, scrape_bulletin

pd.set_option("display.width", 88)
BASE = "http://127.0.0.1:8009"

with requests.Session() as s:
    for path in ("/bulletin/2025-12-05.html", "/drafts/2025-12-06.html"):
        print(path, "allowed:", allowed_by_robots(BASE + path, s))

df = scrape_bulletin(f"{BASE}/bulletin/2025-12-05.html")
print(df.attrs["issued"])
print(df.drop(columns="url").to_string(index=False))
print(df.loc[0, "url"])
print(df.dtypes.astype(str).to_dict())

try:
    scrape_bulletin(f"{BASE}/bulletin/2025-11-30.html")
except SourceError as exc:
    print(textwrap.fill(f"SourceError: {exc}", 86))

html = requests.get(f"{BASE}/bulletin/2025-12-05.html", timeout=10).content.decode()
tables = pd.read_html(io.StringIO(html), attrs={"id": "aq-bulletin"}, na_values=["—"])
print(len(tables))
print(tables[0].to_string(index=False))

