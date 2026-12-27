import time

from fastapi.testclient import TestClient

from pulse_api.main import app

with TestClient(app) as client:
    for path in ("/v1/cities/Pokhara/brief/raw", "/v1/cities/Pokhara/brief"):
        start = time.perf_counter()
        with client.stream("GET", path) as response:
            print(path, response.headers["content-type"])
            for n, line in enumerate(response.iter_lines()):
                if n < 7 and line:
                    print(f"  +{time.perf_counter() - start:.2f}s  {line}")
        print("  ...")
