from agents.analyst_pai import LIMITS, AnalystDeps, analyst
from agents.scripted import call, final, scripted
from pydantic_ai import DeferredToolRequests, DeferredToolResults, ToolDenied

from agents import sql_tools

deps = AnalystDeps(user_id="user-42", engine=sql_tools.make_reader_engine())
model = scripted(
    call("save_report", title="January air", markdown="Biratnagar was worst."),
    final(answer="Report not saved: the reviewer declined.", queries=[]),
)

with analyst.override(model=model):
    first = analyst.run_sync("Save a January report", deps=deps, usage_limits=LIMITS)
    assert isinstance(first.output, DeferredToolRequests)
    for pending in first.output.approvals:
        print("needs approval:", pending.tool_name, pending.args["title"])

    # ... the run is over; store first.all_messages_json() and ask a human ...
    decision = {
        pending.tool_call_id: ToolDenied("Reports need a title with the year.")
        for pending in first.output.approvals
    }
    second = analyst.run_sync(
        message_history=first.all_messages(),
        deferred_tool_results=DeferredToolResults(approvals=decision),
        deps=deps,
        usage_limits=LIMITS,
    )
print("final:", second.output.answer)
tool_return = second.new_messages()[0].parts[0]
print("tool saw:", tool_return.outcome, "-", tool_return.content)
