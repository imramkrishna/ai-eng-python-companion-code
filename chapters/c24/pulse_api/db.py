import datetime as dt
from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class DailyStat(Base):
    __tablename__ = "daily_city_stats"

    city: Mapped[str] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(primary_key=True)
    temp_mean: Mapped[float | None]
    temp_min: Mapped[float | None]
    temp_max: Mapped[float | None]
    rain_mm: Mapped[float | None]
    pm25_mean: Mapped[float | None]
    pm25_max: Mapped[float | None]
    aqi_category: Mapped[str | None]


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(150), index=True)
    city: Mapped[str] = mapped_column(String(50))
    pm25_threshold: Mapped[float]
    email: Mapped[str] = mapped_column(String(254))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


def get_session(request: Request) -> Iterator[Session]:
    """One session per request, closed even if the endpoint raises."""
    with request.app.state.session_factory() as session:
        yield session
