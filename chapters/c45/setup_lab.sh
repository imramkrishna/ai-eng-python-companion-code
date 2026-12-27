set -e
cd /home/claude/work/c45/lab
mkdir -p pulse-lab/{data,logs,scripts}
cd pulse-lab
cp /home/claude/work/c45/data/pulse_hourly_2025.csv data/
cp /home/claude/work/c45/data/raw/legacy_readings.csv data/
cat > scripts/etl.py <<'PY'
"""Tiny stand-in for the Pulse ETL job used in the Linux examples."""

import signal
import sys
import time


def handle_term(signum: int, frame: object) -> None:
    print(f"etl: got signal {signum}, flushing and exiting cleanly", flush=True)
    sys.exit(0)


signal.signal(signal.SIGTERM, handle_term)
print("etl: started, processing batches", flush=True)
while True:
    time.sleep(1)
PY
python3 - <<'PY'
import random
random.seed(45)
levels = ["INFO"] * 14 + ["WARNING"] * 3 + ["ERROR"] * 2
cities = ["kathmandu", "pokhara", "biratnagar", "bharatpur", "dharan"]
msgs = {
    "INFO": ["loaded {n} rows city={c}", "upserted {n} rows city={c}"],
    "WARNING": ["gap of {h}h in pm2_5 city={c}"],
    "ERROR": ["timeout fetching air quality city={c}"],
}
with open("logs/etl-2025-03-14.log", "w") as f:
    for i in range(60):
        lv = random.choice(levels)
        m = random.choice(msgs[lv]).format(
            n=random.randint(20, 24), c=random.choice(cities), h=random.randint(3, 9)
        )
        f.write(f"2025-03-14T06:{i:02d}:00+0545 {lv:<7} pulse.etl {m}\n")
PY
