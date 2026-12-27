import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import date
from typing import Annotated

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from .auth import CurrentUser, authenticate, create_access_token
from .db import Alert, Base, DailyStat, get_session
from .schemas import AlertIn, AlertOut, City, DailyStatOut
from .settings import Settings, get_settings
from .stream import router as stream_router

log = logging.getLogger("pulse_api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine, tables=[Alert.__table__])
    app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
    log.info("startup complete")
    yield  # the app serves requests while suspended here
    engine.dispose()
    log.info("shutdown complete")


app = FastAPI(title="Pulse API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(stream_router)

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


class NotFoundError(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    problem = {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "detail": exc.detail,
        "instance": request.url.path,
    }
    return JSONResponse(problem, status_code=404, media_type="application/problem+json")


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["Server-Timing"] = f"app;dur={elapsed_ms:.1f}"
    log.info("%s %s -> %s", request.method, request.url.path, response.status_code)
    return response


@dataclass
class DateRange:
    """Reusable query parameters: ?start=...&end=...&limit=..."""

    start: date = date(2025, 1, 1)
    end: date = date(2025, 12, 31)
    limit: Annotated[int, Query(ge=1, le=366)] = 31

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "start must be <= end")


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/cities/{city}/daily", tags=["stats"])
def daily_stats(
    city: City, period: Annotated[DateRange, Depends()], session: SessionDep
) -> list[DailyStatOut]:
    stmt = (
        select(DailyStat)
        .where(DailyStat.city == city, DailyStat.date.between(period.start, period.end))
        .order_by(DailyStat.date)
        .limit(period.limit)
    )
    return session.scalars(stmt).all()


@app.post("/v1/auth/token", tags=["auth"])
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], settings: SettingsDep
) -> dict[str, str]:
    user = authenticate(form.username, form.password)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user.username, settings)
    return {"access_token": token, "token_type": "bearer"}


def send_confirmation(email: str, city: str, threshold: float) -> None:
    # Stand-in for an email provider call; runs after the response is sent.
    log.info("confirmation to %s: %s above %.1f", email, city, threshold)


@app.post("/v1/alerts", status_code=status.HTTP_201_CREATED, tags=["alerts"])
def create_alert(
    payload: AlertIn, user: CurrentUser, session: SessionDep, tasks: BackgroundTasks
) -> AlertOut:
    alert = Alert(owner=user.username, **payload.model_dump())
    session.add(alert)
    session.commit()
    tasks.add_task(send_confirmation, alert.email, alert.city, alert.pm25_threshold)
    return alert


@app.get("/v1/alerts", tags=["alerts"])
def list_alerts(user: CurrentUser, session: SessionDep) -> list[AlertOut]:
    stmt = select(Alert).where(Alert.owner == user.username).order_by(Alert.id)
    return session.scalars(stmt).all()


@app.delete(
    "/v1/alerts/{alert_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["alerts"]
)
def delete_alert(alert_id: int, user: CurrentUser, session: SessionDep) -> None:
    alert = session.get(Alert, alert_id)
    if alert is None or alert.owner != user.username:  # 404, not 403: don't leak ids
        raise NotFoundError(f"Alert {alert_id} does not exist")
    session.delete(alert)
    session.commit()
