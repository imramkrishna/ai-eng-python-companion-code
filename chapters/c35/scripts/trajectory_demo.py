"""Score one Atlas agent run against the expected tool sequence."""

from agentevals.trajectory.match import create_trajectory_match_evaluator

from services.atlas_ai.evals.trajectory import tool_names, trajectory_match


def step(*tools: str) -> dict:
    """An assistant message that calls the given tools (arguments omitted)."""
    calls = [
        {"id": f"c{i}", "type": "function", "function": {"name": t, "arguments": "{}"}}
        for i, t in enumerate(tools)
    ]
    return {"role": "assistant", "content": "", "tool_calls": calls}


ask = {"role": "user", "content": "Was March PM2.5 above the national standard?"}
done = {"role": "assistant", "content": "Yes, above the 40 µg/m³ standard."}
actual = [ask, step("search_docs", "run_sql"), done]  # docs first, in parallel
reference = [ask, step("run_sql"), step("search_docs"), done]  # SQL, then docs

got, want = tool_names(actual), tool_names(reference)
print("actual:", got, "expected:", want)
for mode in ("strict", "unordered", "subset", "superset"):
    evaluator = create_trajectory_match_evaluator(
        trajectory_match_mode=mode, tool_args_match_mode="ignore"
    )
    score = evaluator(outputs=actual, reference_outputs=reference)["score"]
    ours = trajectory_match(got, want, mode)
    print(f"{mode:9} ours={ours!s:5} agentevals={score}")
