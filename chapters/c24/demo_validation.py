from pprint import pprint

from fastapi.testclient import TestClient

from pulse_api.main import app

with TestClient(app) as client:  # "with" runs the lifespan (startup/shutdown)
    r = client.get("/v1/cities/Kathmandu/daily", params={"limit": 2})
    print(r.status_code)
    pprint(r.json(), width=88)

    r = client.get("/v1/cities/Lumbini/daily", params={"limit": 0})
    print(r.status_code)
    for error in r.json()["detail"]:
        print(" ", error["loc"], error["msg"][:58])

    r = client.get("/v1/cities/Pokhara/daily", params={"start": "2025-03-01",
                                                       "end": "2025-02-01"})
    print(r.status_code, r.json())
