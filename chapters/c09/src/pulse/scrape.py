"""Scrape the (fictional) Himal Air Watch daily bulletin into a DataFrame."""

import logging
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import pandas as pd
import requests
from bs4 import BeautifulSoup

from pulse.errors import SourceError

log = logging.getLogger(__name__)
USER_AGENT = "pulse-etl/0.9 (+mailto:data@pulselabs.example)"
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def allowed_by_robots(url: str, session: requests.Session) -> bool:
    """Check robots.txt for `url` (a missing robots.txt means 'allowed')."""
    parts = urlsplit(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    response = session.get(robots_url, timeout=10)
    parser = RobotFileParser(robots_url)
    if response.status_code == 404:
        parser.parse([])
    else:
        response.raise_for_status()
        parser.parse(response.text.splitlines())
    return parser.can_fetch(USER_AGENT, url)


def parse_bulletin(html: bytes, base_url: str) -> pd.DataFrame:
    """Extract the station table; fail loudly if the page layout changed."""
    soup = BeautifulSoup(html, "lxml")  # bytes: bs4 honours <meta charset>
    rows = soup.select("table#aq-bulletin tbody tr[data-code]")
    if not rows:
        raise SourceError("bulletin table not found: has the page layout changed?")
    issued = soup.select_one("p.issued")
    records = []
    for tr in rows:
        cells = tr.find_all("td")
        if len(cells) != 4:
            raise SourceError(f"expected 4 cells, got {len(cells)} in {tr!s:.60}")
        link = cells[0].find("a")
        records.append({
            "code": tr["data-code"],
            "name_ne": link.get_text(strip=True),
            "pm2_5": _number(cells[1].get_text(strip=True)),
            "pm10": _number(cells[2].get_text(strip=True)),
            "status": cells[3].get_text(strip=True),
            "url": urljoin(base_url, link["href"]),
        })
    df = pd.DataFrame(records)
    df.attrs["issued"] = issued.get_text(strip=True) if issued else None
    return df


def _number(text: str) -> float | None:
    text = text.translate(DEVANAGARI_DIGITS).replace(",", "")
    try:
        return float(text)
    except ValueError:  # "—", "N/A", "" -> missing
        return None


def scrape_bulletin(url: str, session: requests.Session | None = None) -> pd.DataFrame:
    session = session or requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    if not allowed_by_robots(url, session):
        raise SourceError(f"robots.txt disallows {url}")
    try:
        response = session.get(url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise SourceError(f"could not download {url}: {exc}") from exc
    log.info("fetched %s (%d bytes)", url, len(response.content))
    return parse_bulletin(response.content, response.url)
