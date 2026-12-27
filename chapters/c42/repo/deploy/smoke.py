"""Post-deploy smoke test: is the expected release up, ready and serving?

Usage: python deploy/smoke.py https://atlas.example.com 8d41e07 [--timeout 120]
"""

import argparse
import sys
import time

import httpx


def wait_until_ready(client: httpx.Client, release: str, timeout_s: float) -> None:
    """Poll /readyz until it reports `release` as ready, or raise TimeoutError."""
    deadline = time.monotonic() + timeout_s
    last = "no response yet"
    while time.monotonic() < deadline:
        try:
            response = client.get("/readyz")
            body = response.json()
            if response.status_code == 200 and body.get("release") == release:
                return
            last = f"{response.status_code} {body}"
        except (httpx.TransportError, ValueError) as exc:
            last = f"{type(exc).__name__}: {exc}"
        time.sleep(2)
    raise TimeoutError(f"release {release} not ready after {timeout_s:.0f}s ({last})")


CHECKS = [  # (path, expected status): cheap requests that exercise real routing
    ("/healthz", 200),
    ("/admin/login/", 200),
    ("/api/v1/documents/", 401),  # the API is up and still demands a token
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("base_url")
    parser.add_argument("release")
    parser.add_argument("--timeout", type=float, default=120)
    args = parser.parse_args()

    with httpx.Client(base_url=args.base_url, timeout=10) as client:
        try:
            wait_until_ready(client, args.release, args.timeout)
        except TimeoutError as exc:
            print(f"FAIL {exc}")
            return 1
        print(f"ok   /readyz reports release {args.release}")
        failed = 0
        for path, expected in CHECKS:
            status = client.get(path).status_code
            ok = status == expected
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {path} -> {status} (want {expected})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
