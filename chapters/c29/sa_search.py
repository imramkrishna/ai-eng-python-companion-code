"""Vector search through the SQLAlchemy 2.x ORM."""

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import BigInteger, Integer, Text, create_engine, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from services.atlas_ai.rag.embeddings import HashingEmbeddings


class Base(DeclarativeBase):
    pass


class ChunkRow(Base):
    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    document_id: Mapped[int] = mapped_column(BigInteger)
    owner_id: Mapped[int] = mapped_column(BigInteger)
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB)
    embedding: Mapped[Any] = mapped_column(Vector(1536))


engine = create_engine("postgresql+psycopg://postgres:postgres@localhost:5432/c29")
query_vec = HashingEmbeddings().embed_query("Who approves a production backfill?")

distance = ChunkRow.embedding.cosine_distance(query_vec).label("distance")
stmt = (
    select(ChunkRow.meta["source"].astext, distance)
    .where(ChunkRow.owner_id == 1)
    .order_by(distance)
    .limit(3)
)
with Session(engine) as session:
    for source, dist in session.execute(stmt):
        print(f"{dist:.3f}  {source}")
