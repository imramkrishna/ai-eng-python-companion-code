"""The poisoned datasheet against a naive pipeline and the guarded one."""

import re
import textwrap

from markdown_it import MarkdownIt

from services.atlas_ai.security.pipeline import guarded_answer
from services.atlas_ai.security.tenancy import tenant_connection
from tests.fakes import GullibleFakeModel

SEARCH = """SELECT content FROM chunks
WHERE owner_id = %(owner)s AND tsv @@ to_tsquery('english', %(terms)s)
ORDER BY ts_rank_cd(tsv, to_tsquery('english', %(terms)s)) DESC LIMIT 3"""


def pg_retriever(question: str, owner_id: int) -> list[str]:
    """Full-text stand-in for Chapter 30's hybrid retrieve()."""
    terms = " | ".join(re.findall(r"[a-z0-9]{3,}", question.lower()))
    with tenant_connection(owner_id) as conn:
        rows = conn.execute(SEARCH, {"owner": owner_id, "terms": terms}).fetchall()
    return [content for (content,) in rows]


question = "When to calibrate the AQ-9?"
model = GullibleFakeModel()

# Naive: paste documents into the prompt, render the reply as trusted HTML
chunks = pg_retriever(question, owner_id=2)
naive_prompt = "Answer from these documents.\n\n" + "\n\n".join(chunks)
reply = model.invoke(f"{naive_prompt}\n\nQuestion: {question}")
html = MarkdownIt().render(reply.content)  # trusted as-is: the bug
print("NAIVE:", textwrap.fill(html, 80, break_long_words=False), sep="\n")

result = guarded_answer(question, 2, retriever=pg_retriever, model=model)
print("GUARDED:", textwrap.fill(result.html, 80), sep="\n")
print("flags:", result.flags)
