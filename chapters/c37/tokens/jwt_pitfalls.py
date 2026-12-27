"""Forge an alg=none token, then watch a strict verifier reject it."""

import base64
import json
from datetime import UTC, datetime, timedelta

import jwt

SECRET = "x" * 32 + "-load-me-from-the-environment"


def b64(data: dict) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def naive_verify(token: str) -> dict:
    # VULNERABLE: decodes claims without checking the signature at all
    return jwt.decode(token, options={"verify_signature": False})


def strict_verify(token: str) -> dict:
    return jwt.decode(
        token,
        SECRET,
        algorithms=["HS256"],  # the server decides, never the token header
        audience="atlas-web",
        issuer="https://auth.pulselabs.example",
        options={"require": ["exp", "iat", "sub", "aud", "iss"]},
        leeway=timedelta(seconds=30),  # tolerate small clock skew
    )


def issue(**overrides: object) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": "42",
        "role": "viewer",
        "aud": "atlas-web",
        "iss": "https://auth.pulselabs.example",
        "iat": now,
        "exp": now + timedelta(minutes=10),
    } | overrides
    return jwt.encode(claims, SECRET, algorithm="HS256")


header = b64({"alg": "none", "typ": "JWT"})
payload = b64({"sub": "1", "role": "admin", "exp": 4102444800})
forged = f"{header}.{payload}."  # no signature at all
print("naive :", naive_verify(forged))

cases = {
    "forged alg=none": forged,
    "wrong audience": issue(aud="atlas-ai"),
    "wrong issuer": issue(iss="https://evil.example"),
    "expired": issue(exp=datetime.now(UTC) - timedelta(minutes=5)),
    "valid": issue(),
}
for label, token in cases.items():
    try:
        claims = strict_verify(token)
        print(f"{label:16} -> ok, sub={claims['sub']} role={claims['role']}")
    except jwt.InvalidTokenError as exc:
        print(f"{label:16} -> {type(exc).__name__}: {exc}")
