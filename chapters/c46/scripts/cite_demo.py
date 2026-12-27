"""Inline citations end to end: retrieve, number, generate, check, renumber, render."""

import textwrap

from bench_common import Retrievers, connect, index_corpus
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from services.atlas_ai.rag.citations import (
    SENTENCE,
    check_citations,
    render_markdown,
    renumber,
    strip_markers,
)
from services.atlas_ai.rag.fusion import rrf
from services.atlas_ai.rag.retrieve import RetrievedChunk

QUESTION = (
    "If I am on call during Tihar and work 3 hours on a night incident, what "
    "compensation do I get, and how quickly must I acknowledge a P2 alert?"
)
# What a model might write: two good claims, one invented number, one unsupported.
SCRIPTED = (
    "On-call weeks that include Tihar pay a double stipend [1]. Working more than "
    "2 hours on an incident between 22:00 and 06:00 earns one day off in lieu [1]. "
    "A P2 alert must be acknowledged within 1 hour during working hours [2][9]. "
    "Overtime is also paid at twice the normal rate [4]."
)

with connect() as conn:
    DOC_IDS: dict[str, int] = {}
    r = Retrievers(conn, index_corpus(conn))
    for p in r.passages:
        DOC_IDS.setdefault(p.source, len(DOC_IDS) + 1)
    fused = rrf(
        {
            "bm25": [i for i, _ in r.lexical(QUESTION)],
            "vector": [i for i, _ in r.vector(QUESTION)],
        }
    )[:4]
    chunks = [
        RetrievedChunk(
            id=i,
            document_id=DOC_IDS[r.passages[i].source],
            chunk_index=[p.source for p in r.passages[:i]].count(r.passages[i].source),
            content=r.passages[i].content,
            metadata={"source": r.passages[i].source},
            score=s,
            similarity=None,
            vector_rank=None,
            text_rank=None,
        )
        for i, s in fused
    ]

for n, c in enumerate(chunks, 1):
    print(f"[{n}] {c.metadata['source']:<22} {c.content.splitlines()[0][:52]}")

model = GenericFakeChatModel(messages=iter([AIMessage(SCRIPTED)]))
answer = str(model.invoke(QUESTION).content)
report = check_citations(answer, chunks)
print(f"\nclaims={len(report.claims)} ok={report.ok}")
print(f"invalid numbers: {report.invalid}")
for claim, n in report.unsupported:
    print(f"unsupported by [{n}]: {claim}")

# Drop the failing claim, then renumber the sources for display.
bad = {claim for claim, _ in report.unsupported}
kept = " ".join(s for s in SENTENCE.split(answer) if strip_markers(s) not in bad)
text, cited = renumber(kept, chunks)
print("\n" + render_markdown(textwrap.fill(text, 80), cited))
