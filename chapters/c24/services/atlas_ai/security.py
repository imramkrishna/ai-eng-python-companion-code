import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

from .settings import Settings, get_settings

service_token_header = APIKeyHeader(name="X-Service-Token", auto_error=False)


def require_service_token(
    token: Annotated[str | None, Depends(service_token_header)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Allow only callers that hold the shared service token (Django, Celery)."""
    expected = settings.service_token.get_secret_value()
    # compare_digest takes the same time whether the first or last byte differs
    if token is None or not secrets.compare_digest(token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid service token",
        )
