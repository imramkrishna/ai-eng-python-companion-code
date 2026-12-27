"""Preview the next fire times of crontab expressions before installing them."""

from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.triggers.cron import CronTrigger

KTM = ZoneInfo("Asia/Kathmandu")
now = datetime(2026, 12, 6, 18, 30, tzinfo=KTM)  # a Sunday evening, fixed for the demo

for expr in ["15 6 * * *", "*/15 * * * 1-5", "*/15 * * * mon-fri", "0 2 1 * *"]:
    trigger = CronTrigger.from_crontab(expr, timezone=KTM)
    fire, fires = None, []
    for _ in range(3):
        fire = trigger.get_next_fire_time(fire, fire or now)
        fires.append(fire.strftime("%a %d %b %H:%M"))
    print(f"{expr:<18} -> {', '.join(fires)}")
