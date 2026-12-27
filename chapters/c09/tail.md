## Pagination and authentication

Open-Meteo needs no key and answers each query in one response. Most data APIs make you authenticate and return results page by page. Pulse Labs' own low-cost sensors live in **AirNode Cloud**, a fictional vendor API that does both: OAuth 2.0 for access, cursor pagination for readings.

### Pagination patterns

| Style | Request | Stop when |
|---|---|---|
| Page number / offset | `?page=3` or `?offset=200&limit=100` | A page is short or empty |
| Cursor | `?cursor=<opaque token from last page>` | `next_cursor` is null |
| `Link` header | Follow the `rel="next"` URL | No `next` in `response.links` |

Offsets shift when rows are inserted while you read, causing skipped or duplicated records; cursors stay stable, which is why most modern APIs use them. Whatever the style, a *generator* (Chapter 3) is the natural consumer: the caller sees one flat stream of records, and pages are fetched lazily as the caller asks for more.

### API keys and bearer tokens

An API key is a long secret sent in a header, typically `headers={"X-API-Key": settings.api_key.get_secret_value()}`, with the key loaded from the environment by Chapter 5's pydantic-settings `Settings` and declared as `SecretStr` so it never prints. Never put keys in query strings: URLs end up in server logs, proxy logs and our own retry warnings.

OAuth 2.0's *client-credentials* flow is the machine-to-machine variant: exchange a client ID and secret for a short-lived access token, then send `Authorization: Bearer <token>` until it expires. httpx models this with `httpx.Auth`, whose `auth_flow` is a generator that yields requests and receives responses through `send()`. That lets one logical request become "get a token, call the API, maybe refresh and replay".

PLACEHOLDER_AIRNODE

`yield from self._refresh()` delegates to a sub-generator: the token request travels out to httpx, and the token response comes back in to the `response = yield ...` line inside `_refresh`. `requires_response_body = True` tells httpx to read that body first, so `.json()` works. The token is cached and reused until a minute before expiry, and a `401` triggers exactly one refresh and replay, never a loop. Because the token request goes through the same client, the same transports (and mocks) apply to it.

`scripts/airnode_demo.py` builds `httpx.Client(base_url="https://api.airnode.example", auth=ClientCredentialsAuth(...), transport=httpx.MockTransport(fake))`, where the companion's `tests/fake_airnode.py` serves 250 readings in cursor pages and can revoke tokens. It reads everything with `list(iter_readings(client, "KTM-01"))`, revokes the first token, takes one record from a fresh generator, and prints the fake's request log:

PLACEHOLDER_AIROUT

One token request, three pages (100, 100 and 50 readings), then a null cursor stopped the generator. The cursor is opaque Base64 that our code never inspects. After the revocation, the `401` made the auth flow fetch `tok-2` and replay the request transparently, and `next(...)` on the second generator fetched only one page: laziness at work.

:::warning Secrets in logs
Do not log `request.headers` or `request.content` while debugging auth: both carry credentials. httpx's debug logging prints URLs, one more reason keys never belong in a query string.
:::

## SOAP services with zeep

Banks, government systems and older enterprise software often expose **SOAP** services. Every call is an HTTP `POST` whose body is an XML *envelope*, and the operations and their types are described in a machine-readable contract, the **WSDL** (Web Services Description Language). A WSDL plays the role of an OpenAPI spec, except that SOAP clients usually read it at runtime and generate the call signatures for you.

Our example is a fictional partner, *Himal Stations*, whose WSDL (`soap/stations.wsdl` in the work directory) declares one operation and points at an endpoint served locally by a 30-line `http.server` script. `zeep` (4.3 here) has an inspector that shows what it understood:

```console title="Terminal"
$ python soap/server.py &
$ python -m zeep soap/stations.wsdl
```

PLACEHOLDER_ZEEPOUT

A string goes in; a string, a `dateTime` and two `decimal`s come out (the line continues with `pm25: xsd:decimal, pm10: xsd:decimal`). Now call it:

PLACEHOLDER_SOAPCODE

PLACEHOLDER_SOAPOUT

`create_message` builds the envelope without sending it, which shows what SOAP really is: a `Body` wrapping an element named after the operation, in the service's namespace. `client.service.GetLatestReading(...)` builds the same envelope, posts it with the WSDL's `SOAPAction` header and parses the reply. Because the WSDL declares types, you get a real `datetime` with its `+05:45` offset and `Decimal` values; `serialize_object(..., dict)` turns the result into plain dicts for pandas. Errors arrive as *SOAP Faults*, XML error documents usually sent with status 500, which zeep raises as `Fault`.

zeep uses `requests` underneath. In production pass `transport=zeep.transports.Transport(session=session, timeout=10, operation_timeout=30)` so the WSDL download and every call have timeouts, and wrap `Fault` and `requests.RequestException` in `SourceError`. If a service has no WSDL, you can still `httpx.post` a hand-written envelope with `Content-Type: text/xml` and a `SOAPAction` header, and parse the reply with `lxml`.

## Web scraping with requests and BeautifulSoup

Sometimes data is published only as a web page: a daily bulletin, a price list, a table in a press release. Scraping turns that HTML back into data. It is also the most fragile technique in this chapter, because the page's author never promised you a stable format.

### Ask first: APIs, terms and robots.txt

Look for a better door before scraping. Many pages load their data from a JSON endpoint visible in the browser's Network tab; calling it is faster and sturdier. Otherwise read the site's terms of use and its `robots.txt`, where sites declare which paths automated clients should avoid. It is a convention, not a lock, but ignoring it is how scrapers get blocked and organizations get into legal trouble. Send an honest `User-Agent`, fetch slowly, cache, and never collect personal data you have no right to process.

Our target is the fictional *Himal Air Watch* bulletin served earlier. Its `robots.txt` excludes `/drafts/` and asks for five seconds between requests:

PLACEHOLDER_ROBOTS

The page's table has one row per station (one shown; the real page has five, including an offline sensor shown as `—`):

PLACEHOLDER_HTML

The date uses Devanagari digits (२०८२ is the Bikram Sambat year 2082), and each row carries a `data-code` attribute, a far more stable hook than "the third row".

### A polite, defensive scraper

BeautifulSoup parses HTML into a tree you query with CSS selectors, the same syntax as `document.querySelectorAll`. The module checks `robots.txt`, downloads with `requests` and parses the table:

PLACEHOLDER_SCRAPE

What makes this scraper survive real sites:

- **Bytes in, not text.** BeautifulSoup gets `response.content` and reads the page's own `<meta charset>`, sidestepping the ISO-8859-1 trap from Section 9.2. Without a meta tag, set `response.encoding = response.apparent_encoding` and pass `response.text`.
- **Semantic selectors.** `table#aq-bulletin` and `tr[data-code]` survive cosmetic redesigns that would break "the second table on the page".
- **Loud failures.** Zero rows or a malformed row raise `SourceError`; a scraper that silently returns an empty frame after a redesign is worse than one that crashes.
- **Normalize at the edge.** `_number` maps Devanagari digits with `str.maketrans` and placeholders like `—` to `None`; `urljoin` makes links absolute.
- **One session for robots.txt.** `RobotFileParser.read()` would fetch with `urllib`, its own user agent and no timeout; fetching the file ourselves and calling `parse()` keeps one policy. The parser's `crawl_delay(USER_AGENT)` (5 here) should feed a crawler's throttle.

`scripts/scrape_demo.py` checks two paths against `robots.txt`, scrapes the bulletin, prints the frame without its `url` column, and finally asks for a bulletin that does not exist:

PLACEHOLDER_SCRAPEOUT

The Devanagari names survived, Bharatpur's `—` became `NaN`, and the missing page produced a `SourceError` naming URL and status. (Terminal alignment of Devanagari is imperfect because vowel signs take no width; the data is fine.)

### The shortcut: pandas.read_html

For a clean `<table>`, pandas does the whole job in one call, returning a list of DataFrames:

PLACEHOLDER_READHTML

`attrs=` picks the table and `na_values=` handles the placeholder. You lose what is not cell text: the `data-code` attributes and link targets. Use `read_html` for quick extraction and BeautifulSoup when you need attributes, links or validation.

:::version Literal HTML needs StringIO in pandas 3
pandas 2.1 deprecated passing literal HTML to `read_html`. In pandas 3.0 (3.0.5 here) a string is treated as a path or URL, so `pd.read_html("<table>...")` raises `FileNotFoundError`. Wrap markup in `io.StringIO`.
:::

### When the page is built by JavaScript

`requests` does not run JavaScript. If the table you see in a browser is missing from `response.content`, the page renders it client-side. First look for the JSON request that feeds it; if there is none, drive a headless browser with Playwright (`uv add playwright`, then `uv run playwright install chromium`) and hand the rendered DOM to the same parser:

```python title="scripts/scrape_rendered.py"
from playwright.sync_api import sync_playwright

from pulse.scrape import parse_bulletin

URL = "https://bulletin.example/today"  # a page that renders its table with JS

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(URL, wait_until="networkidle")
    page.wait_for_selector("table#aq-bulletin tbody tr")
    df = parse_bulletin(page.content().encode("utf-8"), URL)  # DOM after scripts
    browser.close()
```

The browser download is unavailable on this machine, so this code was checked against the installed `playwright` 1.63 signatures but not run. A real browser costs hundreds of megabytes and seconds per page; reserve it for sites that truly need it.

## Project checkpoint

Because every source takes an injected client, tests drive the whole stack (source, cache, retries, throttle) through `MockTransport`, offline and fast. Here are three of the five tests in `tests/test_sources.py`; the other two check the tidy columns and the `timezone` parameter:

```python title="tests/test_sources.py (excerpt)"
from datetime import date
from pathlib import Path

import httpx
import pytest
from fake_openmeteo import FakeOpenMeteo

from pulse.errors import SourceError
from pulse.http_client import make_client
from pulse.sources import OpenMeteoAPISource

RAW = Path(__file__).parents[1] / "data" / "raw" / "openmeteo"
DAY = date(2025, 1, 9)


def source_for(fake: FakeOpenMeteo, **kwargs) -> OpenMeteoAPISource:
    client = make_client(transport=httpx.MockTransport(fake), min_interval=0, **kwargs)
    return OpenMeteoAPISource(client)


def test_retries_transient_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda s: None)  # keep the test fast
    fake = FakeOpenMeteo(RAW, failures=[httpx.Response(502), httpx.Response(503)])
    df = source_for(fake).fetch("Pokhara", DAY, DAY)
    assert len(df) == 24 and len(fake.requests) == 4  # 2 failures + 2 endpoints


def test_client_errors_are_not_retried() -> None:
    fake = FakeOpenMeteo(RAW)
    with pytest.raises(SourceError, match="out of allowed range"):
        source_for(fake).fetch("Pokhara", date(2024, 1, 1), date(2024, 1, 2))
    assert len(fake.requests) == 1


def test_cache_serves_repeat_requests(tmp_path: Path) -> None:
    fake = FakeOpenMeteo(RAW)
    for _ in range(3):
        source_for(fake, cache_dir=tmp_path).fetch("Bharatpur", DAY, DAY)
    assert len(fake.requests) == 2
```

```console title="Terminal"
$ uv run pytest -v tests/test_sources.py
tests/test_sources.py::test_fetch_returns_tidy_frame PASSED              [ 20%]
tests/test_sources.py::test_sends_local_timezone_and_dates PASSED        [ 40%]
tests/test_sources.py::test_retries_transient_errors PASSED              [ 60%]
tests/test_sources.py::test_client_errors_are_not_retried PASSED         [ 80%]
tests/test_sources.py::test_cache_serves_repeat_requests PASSED          [100%]

============================== 5 passed in 3.44s ===============================
```

Each test pins down one promise: retries on 5xx, *no* retries on 4xx (exactly one request), and the cache absorbing repeats (three fetches, two requests). `monkeypatch` replaces `time.sleep` before the client is built, which is why `RetryTransport` looks up its sleep function at construction rather than binding it as a default argument. The tests import the fake as a top-level module, so add `pythonpath = ["src", "tests"]` under `[tool.pytest.ini_options]` in `pyproject.toml`.

:::project Pulse milestone
- `sources.py`: `OpenMeteoAPISource(client)` joins weather (forecast or archive) with air quality into the tidy schema.
- `http_client.py`: `make_client()` with cache, retry and throttle transports, ready for Chapter 17's `extract()`.
- `airnode.py`: OAuth client-credentials auth and a cursor-paginated reader; `scrape.py`: a robots-aware bulletin scraper.
:::

## Common pitfalls and best practices

- **Calling without a timeout.** `requests` waits forever by default, and one hung connection stalls a whole cron run. Set a client-wide `httpx.Timeout` with a short connect timeout.
- **Retrying everything, or nothing.** Retrying a `400` wastes quota and hides bugs; not retrying a `503` turns a blip into a failed night. Retry transport errors, `429` and 5xx on idempotent methods, with jittered, capped backoff, and honor `Retry-After`.
- **Hard-wiring the network into sources.** A class that creates its own client cannot be tested offline or reconfigured. Inject the client; test with `MockTransport` and a recording fake.
- **Trusting `response.text`.** It is a decoding guess. Give BeautifulSoup bytes, check `apparent_encoding` for untagged text, and eyeball a Devanagari sample.
- **Building URLs and leaking secrets by hand.** Use `params=` for query strings, headers or `httpx.Auth` for credentials, and `SecretStr` in settings. Keys in URLs end up in logs.
- **Positional, silent scrapers.** Select by ids and data attributes, validate what you extracted, and raise when it changes. Check for an API, the terms and `robots.txt` first.
- **Re-downloading history.** Past weather does not change. Cache successful responses atomically on disk and throttle proactively so you rarely see a `429`.

## Key takeaways

- Status codes are instructions: 4xx means fix the request, 429 means slow down, 5xx and transport errors mean retry with backoff.
- An injected `httpx.Client` is the backbone of testable HTTP code; `MockTransport` exercises real request and parsing code without a network.
- Cross-cutting policies (caching, retries, throttling) belong in stacked transports, so every source gets them unchanged.
- Generators fit pagination, and `httpx.Auth.auth_flow` uses the same machinery to fetch and refresh OAuth tokens.
- SOAP is XML envelopes over `POST`, described by a WSDL; `zeep` turns it into typed Python calls and `Fault` exceptions.
- Scrape politely (robots.txt, honest `User-Agent`, low rate) and defensively (bytes in, semantic selectors, loud failures); every source reports failure as `SourceError`.

## Hands-on exercises

1. **Archive backfill.** Write `scripts/backfill.py` that fetches January 2025 for all five cities with `OpenMeteoAPISource(client, weather_url=ARCHIVE_URL)` and `make_client(cache_dir=...)` against `FakeOpenMeteo`, one week per request, and concatenates the results. *Hint:* a small generator yields the week ranges; catch `SourceError` per city. *Done when:* the frame has 3,720 rows (5 cities × 744 hours) and a second run makes zero requests to the fake.

2. **A smarter retry budget.** Extend `RetryTransport` to accept the HTTP-date form of `Retry-After` (`email.utils.parsedate_to_datetime`) and a `max_total_wait` that caps the sum of sleeps for one request. Test it with an injected `sleep` that records delays. *Done when:* tests prove a date-form header is honored, a `400` is never retried, and recorded sleeps never exceed the budget.

3. **Crawl a bulletin archive.** Add two more pages to `site/bulletin/`, each with a `rel="prev"` link to the day before. Write `iter_bulletins(start_url, max_pages)` that follows the links, waits `crawl_delay()` between fetches, parses each page with `parse_bulletin`, and stops at a missing page; then break one page's table id. *Done when:* you get one DataFrame with a `date` column covering three days, and the broken page raises a `SourceError` naming it.
