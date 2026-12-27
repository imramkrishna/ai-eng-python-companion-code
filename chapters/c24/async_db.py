from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from pulse_api.db import DailyStat

engine = create_async_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c24")
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


async def get_async_session() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session


app = FastAPI()


@app.get("/v1/cities/{city}/worst-day")
async def worst_day(
    city: str, session: Annotated[AsyncSession, Depends(get_async_session)]
) -> dict[str, object]:
    stmt = (
        select(DailyStat.date, DailyStat.pm25_mean)
        .where(DailyStat.city == city, DailyStat.pm25_mean.is_not(None))
        .order_by(DailyStat.pm25_mean.desc())
        .limit(1)
    )
    row = (await session.execute(stmt)).one()  # await: the loop serves others
    return {"city": city, "date": row.date, "pm25_mean": row.pm25_mean}


with TestClient(app) as client:
    print(client.get("/v1/cities/Kathmandu/worst-day").json())
