"""A chat agent over the same server, holding only the read-only token."""

import asyncio
import warnings

from fastmcp.client.transports import StreamableHttpTransport
from langchain.agents import create_agent
from langchain_core._api import LangChainBetaWarning
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

warnings.filterwarnings("ignore", category=LangChainBetaWarning)
from langchain.mcp import MCPAdapter  # noqa: E402

from prtriage.settings import get_settings  # noqa: E402


class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


script = iter(
    [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "get_ci_status",
                    "args": {"repo": "pulselabs/pulse", "number": 44},
                    "id": "call_1",
                }
            ],
        ),
        AIMessage(content="PR #44 has a failing tests check; lint passed."),
    ]
)


async def main() -> None:
    s = get_settings()
    transport = StreamableHttpTransport(
        s.mcp_url, auth=s.mcp_read_token.get_secret_value()
    )
    async with MCPAdapter(transport) as adapter:
        tools = await adapter.list_tools()
        print("tools:", [t.name for t in tools])
        agent = create_agent(ScriptedModel(messages=script), tools)
        state = await agent.ainvoke(
            {"messages": [{"role": "user", "content": "Why is #44 not mergeable?"}]}
        )
    print(state["messages"][-1].content)


asyncio.run(main())
