"""CRUD with the SQLAlchemy ORM: find real sensor gaps and track them as outages."""

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from pulse.db import make_engine
from pulse.outages import Base, Outage, OutageNote

URL = "postgresql+psycopg://postgres:postgres@localhost:5432/c08"


def find_gaps(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """One row per run of consecutive missing values: city, start, end."""
    df = df.sort_values(["city", "time"])
    missing = df[column].isna()
    new_run = (missing != missing.shift()) | (df.city != df.city.shift())
    run_id = new_run.cumsum()[missing]
    return (
        df[missing]
        .groupby(run_id)
        .agg(city=("city", "first"), start=("time", "min"), end=("time", "max"))
    )


engine = make_engine(URL)
Base.metadata.create_all(engine)  # creates outages + outage_notes; others exist

hourly = pd.read_csv("data/pulse_hourly_2025.csv", parse_dates=["time"])
gaps = find_gaps(hourly, "pm2_5")

with Session(engine) as session:
    session.execute(delete(Outage))  # demo only: make the script re-runnable
    # CREATE: plain Python objects, added to the session's unit of work
    session.add_all(
        Outage(city=g.city, sensor="pm2_5", started_at=g.start, ended_at=g.end)
        for g in gaps.itertuples()
    )
    session.commit()

    # READ: select() returns rows; .scalars() unwraps the single ORM entity
    duration = Outage.ended_at - Outage.started_at
    longest = session.scalars(select(Outage).order_by(duration.desc())).first()
    print("outages:", session.scalar(select(func.count()).select_from(Outage)))
    print("longest:", longest)

    # UPDATE: change attributes; the session emits the UPDATE at commit
    longest.status = "investigating"
    longest.notes.append(OutageNote(author="sita", body="Sensor housing flooded."))
    session.commit()

with Session(engine) as session:
    stmt = (
        select(Outage)
        .where(Outage.status != "open")
        .options(selectinload(Outage.notes))  # load notes in one extra query
    )
    for outage in session.scalars(stmt):
        print(outage, outage.status, [n.body for n in outage.notes])

    per_city = (
        select(Outage.city, func.count()).group_by(Outage.city).order_by(Outage.city)
    )
    print(dict(session.execute(per_city).all()))
