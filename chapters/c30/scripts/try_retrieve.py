import sys

from services.atlas_ai.db import connect
from services.atlas_ai.rag.retrieve import retrieve
from tests.fakes import HashingEmbeddings

query, owner_id = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1
with connect("postgresql://postgres:postgres@localhost:5432/c30") as conn:
    hits = retrieve(query, owner_id, k=4, conn=conn, embeddings=HashingEmbeddings())
for h in hits:
    sim = f"{h.similarity:.3f}" if h.similarity is not None else "  -  "
    print(
        f"{h.score:.4f} sim={sim} v={h.vector_rank!s:>4} t={h.text_rank!s:>4} "
        f"{h.source}"
    )
