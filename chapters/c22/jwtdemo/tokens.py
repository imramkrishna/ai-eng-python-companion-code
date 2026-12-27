"""Issue and verify short-lived access tokens with PyJWT."""

import base64
import json
from datetime import UTC, datetime, timedelta

import jwt

SECRET = "change-me-to-32-plus-random-bytes-from-env!!"
ALGORITHM = "HS256"


def issue_access_token(user_id: int, role: str, minutes: int = 5) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
        "iss": "atlas-web",
    }
    return jwt.encode(claims, SECRET, algorithm=ALGORITHM)


def verify_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET,
        algorithms=[ALGORITHM],  # never let the token choose its own algorithm
        issuer="atlas-web",
        options={"require": ["exp", "sub", "iss"]},
    )


def peek(segment: str) -> dict:
    padded = segment + "=" * (-len(segment) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))


if __name__ == "__main__":
    token = issue_access_token(7, "analyst")
    header, payload, signature = token.split(".")
    print("parts:", len(header), len(payload), len(signature))
    print("header: ", peek(header))
    print("payload:", peek(payload))
    print("verified sub:", verify_access_token(token)["sub"])

    tampered = f"{header}.{payload[:-4]}AAAA.{signature}"
    expired = issue_access_token(7, "analyst", minutes=-1)
    for label, bad in [("tampered", tampered), ("expired", expired)]:
        try:
            verify_access_token(bad)
        except jwt.InvalidTokenError as exc:
            print(f"{label}: {type(exc).__name__}: {exc}")
