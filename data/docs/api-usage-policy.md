# Pulse Public API Usage Policy

*Owner: Product Manager, API · Effective 1 January 2025 · Applies to all users of the Pulse API (v1)*

The Pulse API gives developers, researchers, journalists and public-health teams access to hourly weather and air-quality data and daily summaries for Kathmandu, Pokhara, Biratnagar, Bharatpur and Dharan. By using the API you agree to this policy.

## Endpoints

The base URL is `https://api.pulselabs.example/v1/`.

| Endpoint | Returns |
|---|---|
| `GET /v1/cities` | The five cities with coordinates and elevation |
| `GET /v1/readings?city=&start=&end=` | Hourly readings (all columns of the tidy table) |
| `GET /v1/daily?city=&date=` | One row of `daily_city_stats`, including `aqi_category` |
| `GET /v1/aqi/current?city=` | The latest hourly PM2.5 and its indicative category |

A single `/v1/readings` request can cover at most **31 days** of hourly data. All timestamps are local Nepal Time (UTC+05:45).

## Tiers and rate limits

| | Free | Pro | Enterprise |
|---|---|---|---|
| Price | NPR 0 | NPR 4,999 per month | Custom contract |
| Requests per minute | 60 | 600 | 3,000 (default, adjustable) |
| Requests per day | 1,000 | 50,000 | Custom |
| History available | Last 30 days | Since 2016-01-01 | Since 2016-01-01, plus bulk export |
| API keys per account | 1 | 5 | 20 |
| Commercial use | No | Yes | Yes |
| Uptime SLA | None | None | 99.5% monthly |
| Support | Community forum | Email, 2 working days | Dedicated contact, 4 working hours |

- Daily quotas reset at **00:00 NPT (18:15 UTC)**.
- Every response includes the `X-RateLimit-Limit`, `X-RateLimit-Remaining` and `X-RateLimit-Reset` headers.
- When you exceed a limit, the API returns **HTTP 429** with a `Retry-After` header. Clients must wait that long before retrying. Clients that keep sending requests after a 429 may be blocked for 24 hours.

## API keys

- Send your key in the `Authorization: Bearer <key>` header. **Never put a key in a URL query string**, because URLs end up in logs.
- Live keys start with `pk_live_` and test keys start with `pk_test_`. Test keys return the same data but are limited to 100 requests per day.
- **Keys must be rotated every 90 days.** A key expires 90 days after it was created. We email a reminder **14 days before** expiry. During rotation the old and new keys work in parallel for up to **7 days**.
- Use one key per application, and never share keys between organisations.
- If a key leaks (for example, it was committed to a public repository), revoke it in the developer console straight away and email the API support address. We aim to confirm revocation within 1 hour.

## Allowed uses

- Apps, websites and dashboards that show weather or air quality to the public
- Academic research, teaching and student projects
- Journalism and public-health communication, such as school activity advice
- Training machine-learning models, on the **Pro and Enterprise tiers only**, with attribution

## Forbidden uses

- Reselling or redistributing raw API data as a competing data feed or API
- Creating multiple Free accounts, or rotating keys, to get around rate limits
- Scraping the Pulse dashboard instead of using the API
- Presenting Pulse data as official Government of Nepal data
- Using Pulse data as the **sole basis** for medical diagnosis or for emergency life-safety decisions
- Any use that breaks Nepali law or the terms of upstream data providers

## Attribution

Wherever Pulse data is displayed, show the text **"Data: Pulse Labs"** close to the data, with a link to the Pulse website where the medium allows. Weather values come from Open-Meteo, so they must also be credited as **"Weather data by Open-Meteo.com (CC BY 4.0)"**. Printed and broadcast material needs the same text, without the link. Do not use the Pulse logo in a way that suggests Pulse Labs endorses your product.

## Data retention and privacy

- We keep **API request logs** (key ID, endpoint, timestamp, IP address, status code) for **90 days**. IP addresses are truncated after **30 days**. We never store request bodies.
- Usage statistics are aggregated per key and kept for 2 years for billing.
- On request, we delete account data within **30 days** of account closure, except invoices, which Nepali tax rules require us to keep.
- Weather and air-quality data is retained indefinitely and available back to 2016-01-01.

## Changes and deprecation

Breaking changes to v1 are announced at least **6 months** in advance on the status page and by email. v1 will be supported until at least **2027-12-31**.

## Higher limits and contact

- Email **api-support@pulselabs.example** for limit increases, Pro upgrades and key problems. We reply within **2 working days**.
- For temporary increases (for example a hackathon or a smoke-season campaign), we can raise limits for up to **14 days**. Ask at least 5 working days ahead.
- Enterprise contracts and SLAs are handled by the **Product Manager, API**.
