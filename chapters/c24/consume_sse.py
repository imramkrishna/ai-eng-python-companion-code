import time

import httpx

start = time.perf_counter()
url = "http://localhost:8240/v1/cities/Pokhara/brief"
with httpx.stream("GET", url, timeout=10) as response:
    for line in response.iter_lines():
        if line.startswith("data:"):
            print(f"+{time.perf_counter() - start:.2f}s {line}")
