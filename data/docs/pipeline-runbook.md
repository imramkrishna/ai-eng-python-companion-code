# Pulse ETL Pipeline Runbook

*Owner: Head of Data Platform · Audience: on-call Data Engineers · Last reviewed after INC-2025-007*

This runbook covers the production Pulse ETL pipeline. All times are **NPT (UTC+05:45)** unless marked UTC. The production hosts run in UTC, so cron entries are written in UTC. Double-check the 45-minute offset.

## How the pipeline runs

The pipeline extracts hourly weather (Open-Meteo) and air-quality data (Pulse station network) for the five cities. It validates and cleans the data, upserts the `readings` table (primary key `city, time`) and recomputes `daily_city_stats`. Every run writes one row to `pipeline_runs` with its status, row counts and duration.

| Job | Schedule (NPT) | Schedule (UTC cron) | Command |
|---|---|---|---|
| Hourly refresh | every hour at :20 | `35 * * * *` | `pulse-etl backfill --start <yesterday> --end <today>` |
| Daily close | 01:15 daily | `30 19 * * *` | `pulse-etl run --date <yesterday>` |
| Weekly catch-up | Saturday 03:00 | `15 21 * * 5` | `pulse-etl backfill --start <today-7> --end <yesterday>` |

The hourly refresh re-extracts a **48-hour look-back window** (yesterday and today), so late readings that a station uploads from its buffer are picked up automatically. The daily close finalizes yesterday's `daily_city_stats` and its `aqi_category`. Until then, today's daily row is provisional. All jobs run under `flock /var/lock/pulse-etl.lock` so two runs never overlap.

## Rerunning and backfilling

Every command is idempotent. Rows are upserted, so rerunning a day never creates duplicates.

```bash
# Rerun one day
pulse-etl run --date 2025-03-27

# Backfill a range (both ends inclusive)
pulse-etl backfill --start 2025-03-27 --end 2025-03-28
```

Rules:

- A single backfill may cover at most **31 days**. Split longer ranges into monthly chunks.
- Do not start a manual backfill between 01:00 and 02:00 NPT, while the daily close is running.
- Post in `#data-oncall` before and after any manual backfill.
- After a backfill, verify the completeness of the data:

```sql
SELECT city, count(*) AS hours, count(pm2_5) AS pm25_hours
FROM readings
WHERE time >= '2025-03-27' AND time < '2025-03-29'
GROUP BY city ORDER BY city;
```

Each city should have 24 rows per day. A lower `pm25_hours` means the gap is real (see the Data Dictionary on nulls).

To find recent failures, run `SELECT * FROM pipeline_runs WHERE status = 'failed' ORDER BY 1 DESC LIMIT 10;`.

## Data freshness SLOs

- **Hourly freshness:** for every city, the latest **non-null** `pm2_5` and `temperature_2m` values in `readings` are at most **2 hours old**. This is checked every 15 minutes. Target: **99.0%** of checks over a rolling 28-day window, an error budget of about 6.7 hours per window.
- **Daily close:** `daily_city_stats` for the previous day is available by **02:00 NPT** on at least 27 of every 28 days.

Freshness is measured on non-null values, not on row timestamps. That change was made after INC-2025-007, when weather rows kept arriving while PM2.5 was null.

## Alerts and what to do

| Alert | Condition | Severity | First action |
|---|---|---|---|
| `PulseDataStale` | Latest non-null value older than 2 h (P2) or 4 h (P1) for any city | P2 / P1 | Check `pipeline_runs`, then the station heartbeat, then the upstream API. |
| `PulseNullRateHigh` | More than 50% of `pm2_5` values null over the last 3 hours for a city | P2 | Usually a station problem. Check the heartbeat and page the Field Operations Lead. |
| `PulseStationHeartbeatMissing` | No heartbeat from a station for 30 minutes | P2 | Page the Field Operations Lead. Stations buffer **72 hours** of readings locally. |
| `PulseRunFailed` | A `pipeline_runs` row with status `failed`; two consecutive failures escalate to P1 | P2 / P1 | Read the run log by `run_id`, fix, then rerun with `pulse-etl run --date`. |
| `PulseDailyCloseLate` | Yesterday's `daily_city_stats` missing at 02:00 NPT | P2 | Run `pulse-etl run --date <yesterday>` manually. |
| `PulseValueOutOfRange` | More than 10 quarantined rows in one hour | P3 | Inspect the quarantine table; look for sensor faults or a unit change. |
| `PulseUpstreamErrors` | Open-Meteo returns 5xx or timeouts on 3 consecutive attempts | P3 | Retries back off automatically (2 s, 4 s, 8 s); the next hourly refresh catches up. |

P1 pages must be acknowledged within **15 minutes**. P2 alerts must be acknowledged within 1 hour during working hours. P3 alerts become tickets.

## Severity and escalation

- **SEV-1:** the public API or dashboard is down for all cities, or data is permanently lost.
- **SEV-2:** one city's data is missing or stale for more than 2 hours, or wrong data was published.
- **SEV-3:** the service is degraded with no customer impact.

Escalation path (roles, not people):

1. **Primary on-call Data Engineer**: acknowledges and leads the response.
2. **Secondary on-call engineer**: paged automatically if the primary has not acknowledged after 15 minutes.
3. **Head of Data Platform**: after 30 minutes without mitigation, or for any SEV-1.
4. **CTO**: any SEV-1 lasting more than 2 hours.
5. **Field Operations Lead**: station hardware, power and 4G connectivity.
6. **Product Manager, API**: posts on the status page when the public API is affected for more than 30 minutes.
7. **Security Lead**: anything involving credentials, keys or suspicious access.

Open an incident channel named `#inc-<yyyy>-<mm>-<short-name>`. **SEV-1 and SEV-2 incidents need a written postmortem within 5 working days.**

## Known failure modes

- **Station connectivity (SIM, power, modem).** A station stops uploading while weather rows keep arriving. Once the station is restored, backfill the affected days. Anything older than the 72-hour buffer is lost.
- **Timezone mistakes.** The `time` column is naive local NPT. Converting it as if NPT were UTC+05:30 or UTC+06:00 shifts every row. Never store UTC in `readings`.
- **Upstream rate limits and outages.** Open-Meteo errors are retried with exponential backoff, and the weekly catch-up repairs anything left over.
