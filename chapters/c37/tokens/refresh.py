"""Short-lived access tokens, rotating refresh tokens and reuse detection."""

import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import jwt

SECRET = "x" * 32 + "-load-me-from-the-environment"
ACCESS_TTL = timedelta(minutes=10)
REFRESH_TTL = timedelta(days=7)


class TokenReuseError(Exception):
    """A refresh token was presented twice: assume it was stolen."""


@dataclass
class TokenService:
    # In production these sets live in Redis, each entry expiring with its token.
    used: set[str] = field(default_factory=set)
    revoked_families: set[str] = field(default_factory=set)

    def _encode(self, sub: str, kind: str, ttl: timedelta, family: str) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": sub,
            "typ": kind,
            "fam": family,  # every refresh in one login chain shares a family
            "jti": secrets.token_urlsafe(12),
            "iat": now,
            "exp": now + ttl,
        }
        return jwt.encode(claims, SECRET, algorithm="HS256")

    def login(self, user_id: str) -> dict[str, str]:
        family = secrets.token_urlsafe(8)
        return {
            "access": self._encode(user_id, "access", ACCESS_TTL, family),
            "refresh": self._encode(user_id, "refresh", REFRESH_TTL, family),
        }

    def refresh(self, refresh_token: str) -> dict[str, str]:
        claims = jwt.decode(
            refresh_token, SECRET, algorithms=["HS256"], options={"require": ["jti"]}
        )
        if claims["typ"] != "refresh":
            raise jwt.InvalidTokenError("not a refresh token")
        if claims["fam"] in self.revoked_families:
            raise jwt.InvalidTokenError("session revoked")
        if claims["jti"] in self.used:
            self.revoked_families.add(claims["fam"])  # kill the whole chain
            raise TokenReuseError("refresh token reused; family revoked")
        self.used.add(claims["jti"])
        return {
            "access": self._encode(claims["sub"], "access", ACCESS_TTL, claims["fam"]),
            "refresh": self._encode(
                claims["sub"], "refresh", REFRESH_TTL, claims["fam"]
            ),
        }


if __name__ == "__main__":
    service = TokenService()
    first = service.login("42")
    second = service.refresh(first["refresh"])  # legitimate client rotates
    print("rotated:", first["refresh"][-10:], "->", second["refresh"][-10:])

    for who, token in [("attacker", first["refresh"]), ("user", second["refresh"])]:
        try:
            service.refresh(token)
            print(f"{who}: refreshed")
        except (TokenReuseError, jwt.InvalidTokenError) as exc:
            print(f"{who}: {type(exc).__name__}: {exc}")
