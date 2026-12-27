import asyncio

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough

from services.atlas_ai.rag.lc_chain import format_sources
from services.atlas_ai.rag.lc_index import (
    MarkdownDirectoryLoader,
    build_memory_store,
    split_markdown,
)
from tests.fakes import HashingEmbeddings, scripted

store = build_memory_store(
    split_markdown(MarkdownDirectoryLoader("data/docs").load()), HashingEmbeddings()
)
retriever = store.as_retriever(search_kwargs={"k": 3}).with_config(
    run_name="docs_retriever"
)
prompt = ChatPromptTemplate.from_template(
    "Sources:\n{context}\n\nQuestion: {question}\nAnswer with citations."
)
model = scripted("Keys expire after 90 days [1].")
chain = (
    {"question": RunnablePassthrough(), "docs": retriever}
    | RunnablePassthrough.assign(context=lambda s: format_sources(s["docs"]))
    | prompt
    | model
    | StrOutputParser()
)


async def main() -> None:
    question = "When do API keys expire?"
    async for event in chain.astream_events(question, version="v2"):
        kind = event["event"]
        if kind == "on_retriever_end":
            for doc in event["data"]["output"]:
                print(f"[{event['name']}] {doc.id}")
        elif kind == "on_chat_model_stream":
            print(event["data"]["chunk"].content, end="", flush=True)
    print()


asyncio.run(main())
