from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call

runaway = [call("run_sql", "bad", sql="DELETE FROM readings")] + [
    call("run_sql", f"c{i}", sql=f"SELECT count(*) FROM readings WHERE pm2_5 > {i}")
    for i in range(20)
]
agent = build_agent(ScriptedChatModel(messages=iter(runaway)))
result = agent.invoke(
    {"messages": [{"role": "user", "content": "Count everything, forever."}]},
    context=AnalystContext(user_id="u-7"),
)
for m in result["messages"][1:]:
    text = m.content if m.type != "ai" or m.content else f"-> {m.tool_calls[0]['args']}"
    print(f"{m.type:>4}: {str(text).replace(chr(10), ' / ')[:76]}")
