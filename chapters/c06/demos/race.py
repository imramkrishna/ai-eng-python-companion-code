import threading
import time
from contextlib import nullcontext

balance = 0
lock = threading.Lock()


def deposit(times: int, use_lock: bool) -> None:
    global balance
    for _ in range(times):
        with lock if use_lock else nullcontext():
            current = balance  # read
            time.sleep(0)  # a thread switch can land here...
            balance = current + 1  # ...and this write clobbers another's


def run(use_lock: bool) -> int:
    global balance
    balance = 0
    threads = [
        threading.Thread(target=deposit, args=(1_000, use_lock)) for _ in range(4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return balance


print(f"without lock: {run(use_lock=False)} (expected 4000)")
print(f"with lock:    {run(use_lock=True)} (expected 4000)")
