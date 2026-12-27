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
