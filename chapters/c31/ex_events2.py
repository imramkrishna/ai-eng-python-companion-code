import asyncio
from ex_rag import QUESTION, build_rag_chain, reply, retriever, scripted
chain = build_rag_chain(retriever.with_config(run_name="docs"), scripted(reply))
async def show() -> None:
    async for event in chain.astream_events(QUESTION, version="v2"):
        if event["event"] == "on_retriever_end":
            print("sources:", [d.id for d in event["data"]["output"]][:2])
        elif event["event"] == "on_chain_end" and event["name"] == "atlas_rag":
            print("answer:", event["data"]["output"].citations[0])
asyncio.run(show())
