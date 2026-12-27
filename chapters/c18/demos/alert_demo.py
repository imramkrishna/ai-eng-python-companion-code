"""Run the checks and send a Slack alert through a mock transport."""

import json
from datetime import date, datetime

import httpx
from sqlalchemy import create_engine

from pulse.config import get_settings
from pulse.monitoring import KTM, configure_pipeline_logging, format_alert
from pulse.monitoring import run_checks, send_slack


def fake_slack(request: httpx.Request) -> httpx.Response:
    print(f"POST {request.url.path}\n{json.loads(request.content)['text']}")
    return httpx.Response(200, text="ok")


configure_pipeline_logging(json=False)
engine = create_engine(get_settings().database_url)
now = datetime(2025, 3, 17, 9, 0, tzinfo=KTM)  # pretend it is 09:00 on 17 March
checks = run_checks(engine, run_date=date(2025, 3, 15), now=now)
for check in checks:
    print(f"{'ok  ' if check.ok else 'FAIL'} {check.name:<11} {check.detail}")

url = "https://hooks.slack.com/services/T000/B000/XXXX"
for transport in [
    httpx.MockTransport(fake_slack),
    httpx.MockTransport(lambda request: httpx.Response(500)),
]:
    with httpx.Client(transport=transport) as client:
        send_slack(url, format_alert(checks, run_id="a1b2c3d4"), client)
