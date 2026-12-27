import pytest

from services.atlas_ai.db import connect
from services.atlas_ai.rag.answer import extract_citations
from services.atlas_ai.rag.retrieve import retrieve
from tests.fakes import HashingEmbeddings

URL = "postgresql://postgres:postgres@localhost:5432/c30"
SALARY = "What is the salary of the Head of Data Platform?"


@pytest.fixture
def conn():
    with connect(URL) as connection:
        yield connection


def test_owner_never_sees_other_owners_chunks(conn):
    hits = retrieve(SALARY, owner_id=1, conn=conn, embeddings=HashingEmbeddings())
    assert hits and all(
        h.metadata["source"] != "hr-compensation-notes.md" for h in hits
    )


def test_invented_citation_numbers_are_dropped(conn):
    chunks = retrieve("annual leave", 1, k=2, conn=conn, embeddings=HashingEmbeddings())
    citations = extract_citations("18 days [1], see also [7].", chunks)
    assert [c.n for c in citations] == [1]
