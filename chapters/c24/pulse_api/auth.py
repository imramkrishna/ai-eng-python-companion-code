from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from pydantic import BaseModel

from .settings import Settings, get_settings

password_hash = PasswordHash.recommended()  # Argon2id
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/auth/token")

# Stand-in user store; in Atlas, users live in Django (Chapter 22).
FAKE_USERS = {
    "sita": {"username": "sita", "hashed_password": password_hash.hash("monsoon-2025")},
}


class User(BaseModel):
    username: str


def authenticate(username: str, password: str) -> User | None:
    record = FAKE_USERS.get(username)
    if record is None or not password_hash.verify(password, record["hashed_password"]):
        return None
    return User(username=username)


def create_access_token(subject: str, settings: Settings) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    secret = settings.jwt_secret.get_secret_value()
    return jwt.encode(claims, secret, algorithm=settings.jwt_algorithm)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],  # never trust the token's own "alg"
        )
    except jwt.InvalidTokenError:
        raise unauthorized from None
    username = claims.get("sub")
    if username not in FAKE_USERS:
        raise unauthorized
    return User(username=username)


CurrentUser = Annotated[User, Depends(get_current_user)]
