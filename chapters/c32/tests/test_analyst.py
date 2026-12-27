from langchain_core.messages import AIMessage

from agents.analyst import AnalystContext, build_agent
from agents.fakes import ScriptedChatModel, call


def run(script, question="q", role="viewer"):
    agent = build_agent(ScriptedChatModel(messages=iter(script)))
    ctx = AnalystContext(user_id="test", role=role)
    ask = {"messages": [{"role": "user", "content": question}]}
    out = agent.invoke(ask, context=ctx)
    return out["messages"]


def test_unsafe_sql_becomes_error_message():
    messages = run([call("run_sql", "c1", sql="DROP TABLE readings"), AIMessage("no")])
    tool_msg = messages[2]
    assert tool_msg.status == "error"
    assert "Only SELECT" in tool_msg.content


def test_viewer_rows_are_capped():
    sql = "SELECT * FROM readings"
    messages = run([call("run_sql", "c1", sql=sql), AIMessage("done")])
    assert messages[2].content.endswith("(20 rows)")


def test_runaway_model_is_stopped():
    script = [call("list_tables", f"c{i}") for i in range(50)]
    messages = run(script)
    assert "Model call limits exceeded" in messages[-1].content
