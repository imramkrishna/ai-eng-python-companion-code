"""A worker that ignores SIGTERM: the kind kill -9 exists for."""

import signal
import time

signal.signal(signal.SIGTERM, signal.SIG_IGN)
time.sleep(600)
