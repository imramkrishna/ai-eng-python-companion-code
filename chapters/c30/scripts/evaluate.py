"""Score retrieval and answers on the Atlas golden set (offline models)."""

import json
from pathlib import Path

from services.atlas_ai.db import connect
from services.atlas_ai.rag.answer import RagPipeline
from services.atlas_ai.rag.retrieve import retrieve
from tests.fakes import ExtractiveFakeChatModel, HashingEmbeddings

K = 6
lines = Path("data/eval/atlas_golden.jsonl").read_text().splitlines()
golden = [json.loads(line) for line in lines]
embeddings = HashingEmbeddings()


def expected_docs(item: dict) -> set[str]:
    doc = item["expected_doc"]
    return set(doc) if isinstance(doc, list) else {doc} if doc else set()


hits = reciprocal_ranks = answerable = 0
abstain_ok = cited_ok = must_hit = must_total = 0
with connect("postgresql://postgres:postgres@localhost:5432/c30") as conn:
    rag = RagPipeline(
        model=ExtractiveFakeChatModel(),
        embeddings=embeddings,
        conn=conn,
        min_similarity=0.05,
    )
    for item in golden:
        wanted = expected_docs(item)
        result = rag.answer(item["question"], owner_id=1)
        if not wanted:  # unanswerable: the only right move is to abstain
            abstain_ok += result.abstained
            continue
        answerable += 1
        chunks = retrieve(item["question"], 1, k=K, conn=conn, embeddings=embeddings)
        sources = [c.metadata["source"] for c in chunks]
        rank = next((i for i, s in enumerate(sources, 1) if s in wanted), None)
        hits += rank is not None
        reciprocal_ranks += 1 / rank if rank else 0
        cited = {c.source for c in result.citations}
        cited_ok += bool(cited) and cited <= wanted  # cites only the right docs
        for fact in item["must_include"]:
            must_total += 1
            must_hit += fact.lower() in result.text.lower()
        print(
            f"{item['id']} rank={rank!s:>4} abstained={result.abstained!s:<5} "
            f"{result.text[:52]}"
        )

unanswerable = len(golden) - answerable
print(
    f"\nretrieval   hit@{K} = {hits / answerable:.2f}   "
    f"MRR = {reciprocal_ranks / answerable:.2f}   (n={answerable})"
)
print(
    f"answers     right-doc citations = {cited_ok / answerable:.2f}   "
    f"must-include facts = {must_hit / must_total:.2f}"
)
print(f"abstention  correct on unanswerable = {abstain_ok}/{unanswerable}")
