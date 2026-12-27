import asyncio
import warnings

from langchain.agents import create_agent
from langchain_core._api import LangChainBetaWarning
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

warnings.filterwarnings("ignore", category=LangChainBetaWarning)
from langchain.mcp import MCPAdapter  # noqa: E402

from pulse.mcp_server import mcp  # noqa: E402


class ScriptedModel(GenericFakeChatModel):
    """Offline stand-in for a chat model: replays scripted messages."""

    def bind_tools(self, tools, **kwargs):  # tools are ignored by the script
        return self


script = iter(
    [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "get_daily_stats",
                    "args": {"city": "kathmandu", "day": "2025-01-15"},
                    "id": "call_1",
                }
            ],
        ),
        AIMessage(content="Kathmandu was Unhealthy on 15 January (PM2.5 89.4)."),
    ]
)


async def main() -> None:
    async with MCPAdapter(mcp) as adapter:
        tools = await adapter.list_tools()
        for t in tools:
            print(f"{t.name}: {t.description[:40]} | args={list(t.args)}")
        agent = create_agent(ScriptedModel(messages=script), tools)
        state = await agent.ainvoke(
            {"messages": [{"role": "user", "content": "AQI in Kathmandu, Jan 15?"}]}
        )
    for msg in state["messages"]:
        text = msg.content if isinstance(msg.content, str) else msg.content[0]["text"]
        print(f"{msg.type:>5}: {text or msg.tool_calls[0]['name']}"[:86])


asyncio.run(main())
