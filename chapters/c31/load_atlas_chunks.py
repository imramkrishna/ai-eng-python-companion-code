# Simulates Chapter 30's ingest: fill the Atlas chunks table directly with SQL.
import json

import psycopg

from services.atlas_ai.rag.lc_index import MarkdownDirectoryLoader, split_markdown
from tests.fakes import HashingEmbeddings

emb = HashingEmbeddings()
docs = MarkdownDirectoryLoader("data/docs").load()
with psycopg.connect("postgresql://postgres:postgres@localhost:5432/c31") as conn:
    conn.execute("TRUNCATE chunks")
    for doc_id, doc in enumerate(docs, start=1):
        owner = 1 if doc_id != 7 else 2
        for c in split_markdown([doc]):
            conn.execute(
                "INSERT INTO chunks (document_id, owner_id, chunk_index, content,"
                " metadata, embedding) VALUES (%s,%s,%s,%s,%s,%s)",
                (
                    doc_id,
                    owner,
                    c.metadata["chunk_index"],
                    c.page_content,
                    json.dumps(c.metadata),
                    str(emb.embed_query(c.page_content)),
                ),
            )
print("loaded")
