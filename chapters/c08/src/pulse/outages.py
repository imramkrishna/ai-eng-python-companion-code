"""ORM models for sensor outages that the operations team tracks and annotates."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from pulse.db import metadata


class Base(DeclarativeBase):
    metadata = metadata  # share the Core MetaData: one schema, one create_all()


class Outage(Base):
    __tablename__ = "outages"

    id: Mapped[int] = mapped_column(primary_key=True)
    city: Mapped[str] = mapped_column(ForeignKey("cities.name"), index=True)
    sensor: Mapped[str] = mapped_column(String(30))
    started_at: Mapped[datetime]
    ended_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(String(20), default="open")
    notes: Mapped[list[OutageNote]] = relationship(
        back_populates="outage", cascade="all, delete-orphan", order_by="OutageNote.id"
    )

    @property
    def hours(self) -> int:
        return int((self.ended_at - self.started_at).total_seconds() // 3600) + 1

    def __repr__(self) -> str:
        start = f"{self.started_at:%b %d %H:%M}"
        return f"Outage({self.city}, {self.sensor}, {start}, {self.hours}h)"


class OutageNote(Base):
    __tablename__ = "outage_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    outage_id: Mapped[int] = mapped_column(ForeignKey("outages.id", ondelete="CASCADE"))
    author: Mapped[str] = mapped_column(String(50))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    outage: Mapped[Outage] = relationship(back_populates="notes")
