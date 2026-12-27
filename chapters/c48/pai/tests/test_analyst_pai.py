from agents.analyst_pai import AnalystAnswer, analyst
from agents.scripted import call, final, scripted
from pydantic_ai import DeferredToolRequests, DeferredToolResults
from pydantic_ai.models.test import TestModel

SQL = "SELECT count(*) AS n FROM cities"


def test_every_tool_schema_is_callable(deps):
    # TestModel calls each non-approval tool once with schema-valid arguments
    model = TestModel(call_tools=["list_tables", "describe_table"])
    with analyst.override(model=model):
        result = analyst.run_sync("anything", deps=deps)
    names = [
        p.tool_name
        for m in result.all_messages()
        for p in m.parts
        if p.part_kind == "tool-call"
    ]
    assert names[:2] == ["list_tables", "describe_table"]
    assert isinstance(result.output, AnalystAnswer)


def test_unsafe_sql_is_retried_not_executed(deps):
    model = scripted(
        call("run_sql", sql="DROP TABLE cities"),
        call("run_sql", sql=SQL),
        final(answer="There are 5 cities.", queries=[SQL]),
    )
    with analyst.override(model=model):
        result = analyst.run_sync("How many cities?", deps=deps)
    returns = [
        p
        for m in result.all_messages()
        for p in m.parts
        if p.part_kind == "tool-return" and p.tool_name == "run_sql"
    ]
    assert [r.outcome for r in returns] == ["retried", "success"]
    assert "5" in returns[1].content


def test_report_waits_for_approval_then_saves(deps, tmp_path):
    model = scripted(
        call("save_report", title="Cities 2025", markdown="Five cities."),
        final(answer="Saved.", queries=[]),
    )
    with analyst.override(model=model):
        first = analyst.run_sync("save it", deps=deps)
        assert isinstance(first.output, DeferredToolRequests)
        assert not any(tmp_path.rglob("*.md"))  # nothing written before approval
        call_id = first.output.approvals[0].tool_call_id
        analyst.run_sync(
            message_history=first.all_messages(),
            deferred_tool_results=DeferredToolResults(approvals={call_id: True}),
            deps=deps,
        )
    assert (tmp_path / "test" / "cities-2025.md").read_text().startswith("# Cities")
