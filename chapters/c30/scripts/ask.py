"""Ask Atlas offline: real database, fake embeddings and a fake chat model."""

import sys

from services.atlas_ai.db import connect
from services.atlas_ai.rag.answer import RagPipeline
from tests.fakes import ExtractiveFakeChatModel, HashingEmbeddings

question, owner_id = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
with connect("postgresql://postgres:postgres@localhost:5432/c30") as conn:
    rag = RagPipeline(
        model=ExtractiveFakeChatModel(),
        embeddings=HashingEmbeddings(),
        conn=conn,
        min_similarity=0.05,  # hashing vectors score lower than real embeddings
    )
    result = rag.answer(question, owner_id)
print(result.text)
for c in result.citations:
    print(
        f"  [{c.n}] {c.source} > {c.section} (document {c.document_id}, "
        f"chunk {c.chunk_index})"
    )
