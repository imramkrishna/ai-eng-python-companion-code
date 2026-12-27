"""Skeleton analyst: one parameterized query instead of Chapter 32's SQL agent.

The contract is what matters here: (question, owner_id) -> answer with figures.
"""

import calendar
import re
from datetime import date

from ..db import connect_warehouse

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}

WORST_MONTH_SQL = """
SELECT city, round(avg(pm25_mean)::numeric, 1) AS pm25, count(*) AS days
FROM daily_city_stats
WHERE date >= %(start)s AND date < %(end)s AND pm25_mean IS NOT NULL
GROUP BY city
ORDER BY pm25 DESC
"""


def _month(question: str) -> date | None:
    m = re.search(r"\b([a-z]+)\s+(\d{4})\b", question.lower())
    if m and m.group(1) in MONTHS:
        return date(int(m.group(2)), MONTHS[m.group(1)], 1)
    return None


def skeleton_analyst(question: str, owner_id: int) -> str:
    start = _month(question)
    if start is None:
        return "The skeleton analyst only answers 'worst PM2.5 in <Month YYYY>'."
    end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
    with connect_warehouse() as conn:
        rows = conn.execute(WORST_MONTH_SQL, {"start": start, "end": end}).fetchall()
    if not rows:
        return f"The warehouse has no PM2.5 data for {start:%B %Y}."
    city, pm25, days = rows[0]
    runner_up = f" (next: {rows[1][0]}, {rows[1][1]} µg/m³)" if len(rows) > 1 else ""
    return (
        f"{city.title()} had the worst average PM2.5 in {start:%B %Y}: "
        f"{pm25} µg/m³ over {days} days{runner_up}."
    )
