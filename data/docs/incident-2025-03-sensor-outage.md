# Postmortem INC-2025-007: Kathmandu PM2.5 Sensor Outage During Forest-Fire Smoke

*Severity: SEV-2 · Status: Closed · Author: Primary on-call Data Engineer · Reviewed by: Head of Data Platform · Published: 2025-04-03*

This is a blameless postmortem. It describes what happened, why it happened and what we are changing. It does not assign individual fault.

## Summary

From **2025-03-27 13:00 NPT**, the Kathmandu air-quality station **KTM-01** stopped uploading readings. Pre-monsoon forest-fire smoke was building over the Kathmandu Valley at the time. Weather data for Kathmandu kept arriving, so the pipeline kept writing rows, but every `pm2_5` and `pm10` value was null. Our freshness check looked only at row timestamps, so no alert fired. A staff member noticed the gap **19 hours and 10 minutes** later. Uploads resumed at 12:15 on 2025-03-28. Every missing reading was recovered from the station's local buffer and backfilled, so no data was permanently lost.

## Impact

- Kathmandu PM2.5 and PM10 were missing from the dashboard and the public API for **23 hourly values**, from 2025-03-27 13:00 to 2025-03-28 11:00 NPT.
- The Kathmandu daily category for 2025-03-27 could not be computed at the 01:15 daily close, because only 13 valid hours were available and the minimum is 18. The **07:00 morning bulletin on 28 March** went out without a Kathmandu category during a smoke episode.
- Two API customers reported the gap to API support.
- After the backfill, the Kathmandu daily mean for 2025-03-27 was **38.4 µg/m³**, which is **Unhealthy for Sensitive Groups**.
- Permanent data loss: **none**.

## Timeline (NPT)

| Time | Event |
|---|---|
| 2025-03-27 12:00 | Last hourly PM2.5 value from KTM-01 stored before the outage. |
| 2025-03-27 13:04 | Last heartbeat from the KTM-01 4G modem. |
| 2025-03-27 13:20 | Hourly refresh succeeds and writes Kathmandu rows with null `pm2_5`. No alert fires. |
| 2025-03-28 01:15 | Daily close runs. Kathmandu `aqi_category` for 2025-03-27 is null (13 of 24 hours). |
| 2025-03-28 07:00 | Morning bulletin is published without a Kathmandu category. |
| 2025-03-28 08:10 | The Air Quality Scientist notices the missing Kathmandu data while preparing a smoke update and posts in `#data-oncall`. |
| 2025-03-28 08:25 | The primary on-call Data Engineer acknowledges, declares a SEV-2 and opens `#inc-2025-03-ktm-pm25`. |
| 2025-03-28 08:40 | The Product Manager, API posts a status-page notice. |
| 2025-03-28 09:05 | Cause narrowed to station connectivity. The gateway shows no KTM-01 heartbeat since 13:04 the previous day. |
| 2025-03-28 09:40 | The Field Operations Lead dispatches a technician to the site. |
| 2025-03-28 11:30 | Technician on site. The modem's prepaid data pack had expired. |
| 2025-03-28 12:15 | Data pack renewed. KTM-01 resumes uploading and starts replaying its 72-hour local buffer. |
| 2025-03-28 13:05 | `pulse-etl backfill --start 2025-03-27 --end 2025-03-28` completes. `daily_city_stats` for 2025-03-27 is recomputed. |
| 2025-03-28 13:30 | All 23 hourly values verified present. Incident resolved and status page updated. |

**Time to detect:** 19 h 10 min. **Time to resolve:** 24 h 30 min from the start of the outage.

## Root cause

The KTM-01 modem runs on a **prepaid 4G data pack** that had to be renewed by hand every month. The renewal reminder lived in one staff member's personal calendar, and that person was on leave. When the pack expired, the station kept measuring and buffering readings but could not upload them.

## Contributing factors

1. **Freshness was measured on row timestamps.** Weather rows kept arriving, so the newest Kathmandu row was always recent, even though its PM2.5 was null.
2. **There was no null-rate or station-heartbeat alert.** A station that was online but silent looked healthy.
3. **The hourly refresh only re-extracted the current day.** Buffered readings for 27 March were not picked up automatically and needed a manual backfill.
4. **The runbook had no section on station connectivity**, so the first 40 minutes were spent checking the upstream API.

## What went well

- The station's **72-hour buffer** meant nothing was lost.
- Backfills are idempotent, so the repair took a single command with no cleanup.
- Customer communication started within 30 minutes of acknowledgement.

## Action items

| # | Action | Owner (role) | Due | Status |
|---|---|---|---|---|
| 1 | Measure freshness on the latest **non-null** `pm2_5` and `temperature_2m` per city | Data Engineer | 2025-04-04 | Done |
| 2 | Add a `PulseNullRateHigh` alert (more than 50% null `pm2_5` over 3 hours) | Head of Data Platform | 2025-04-11 | Done |
| 3 | Make the hourly refresh use a 48-hour look-back (`backfill` yesterday to today) | Data Engineer | 2025-04-11 | Done |
| 4 | Add a `PulseStationHeartbeatMissing` alert (no heartbeat for 30 minutes) | Platform Engineer | 2025-04-18 | Done |
| 5 | Move all station SIMs to annual postpaid plans, tracked in a shared Operations calendar | Field Operations Lead | 2025-04-30 | Done |
| 6 | Add station connectivity to the pipeline runbook's known failure modes | Head of Data Platform | 2025-04-07 | Done |
| 7 | Show "Insufficient data" instead of a blank in the morning bulletin | Air Quality Scientist | 2025-04-15 | Done |

## Lessons

A missing value is a signal too. Monitor what users actually consume (non-null PM2.5), not just whether the pipeline ran.
