import logging

from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call
from langchain_core.messages import AIMessage

logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)

script = [
    call("describe_table", "c1", table="daily_city_stats"),
    call(
        "run_sql",
        "c2",
        sql=(
            "SELECT city, round(avg(pm25_mean), 1) AS pm25 FROM daily_city_stats "
            "WHERE date >= '2025-07-01' AND date < '2025-08-01' "
            "GROUP BY city ORDER BY pm25"
        ),
    ),
    AIMessage(
        content="July was clean everywhere: all five cities averaged "
        "9.2-9.4 µg/m³ PM2.5, with Kathmandu highest at 9.4."
    ),
]
agent = build_agent(ScriptedChatModel(messages=iter(script)))
result = agent.invoke(
    {"messages": [{"role": "user", "content": "How clean was the air in July?"}]},
    context=AnalystContext(user_id="u-42", role="viewer"),
)
for m in result["messages"]:
    print(f"{m.type:>6}: {(m.content or str(m.tool_calls))[:72]!r}")
