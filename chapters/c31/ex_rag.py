import textwrap

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from services.atlas_ai.rag.lc_chain import build_rag_chain
from services.atlas_ai.rag.lc_index import (
    MarkdownDirectoryLoader,
    build_memory_store,
    split_markdown,
)
from tests.fakes import HashingEmbeddings, scripted

QUESTION = (
    "A key was exposed in a public repository. How fast must it be revoked and rotated?"
)

chunks = split_markdown(MarkdownDirectoryLoader("data/docs").load())
store = build_memory_store(chunks, HashingEmbeddings())
retriever = store.as_retriever(search_kwargs={"k": 4})

reply = AIMessage(
    content="",
    tool_calls=[
        {
            "name": "CitedAnswer",
            "args": {
                "answer": "Revoke it in the developer console straight away and "
                "email API support [2]. Rotate the secret within 1 hour and "
                "report it as a security incident [1].",
                "source_ids": [2, 1, 2, 9],
            },
            "id": "call_1",
        }
    ],
)
chain = build_rag_chain(retriever, scripted(reply))
answer = chain.invoke(QUESTION)
print(textwrap.fill(answer.text, 80))
for citation in answer.citations:
    print(citation)

nothing = RunnableLambda(lambda q: [])  # a retriever that finds no chunks
print(build_rag_chain(nothing, scripted()).invoke(QUESTION).text)
