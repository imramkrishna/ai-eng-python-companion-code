para("A text answer is fine for chat,", "Atlas also needs answers a program can use: figures to chart, and the SQL behind them for an audit trail. `response_format` makes the agent finish with a validated Pydantic object. With `ToolStrategy`, the schema is offered as one more tool; when the model calls it, the agent validates the arguments and ends the run.")
para("The validated object lands", "The object lands in `result[\"structured_response\"]`. The model calls a tool named after the class, and the docstring and field descriptions become its description, so write them as carefully as a tool docstring.")
para("There are two strategies.", "`ToolStrategy` works with any tool-calling model; `ProviderStrategy` uses the provider's native structured-output mode; passing the bare class lets LangChain pick. Structured figures also enable a cheap groundedness check (Exercise 2).")
para("Reads are safe to automate.", "Actions with consequences deserve a human checkpoint. `HumanInTheLoopMiddleware` pauses *before* a gated tool executes and waits for a decision: `approve`, `edit` (change the arguments), `reject` (with a reason the model sees) or `respond` (answer on the tool's behalf).")
para("Pausing means the agent's entire state", "The paused state must survive until a human clicks a button, maybe after the weekend. That requires a **checkpointer**: LangGraph saves state after every step under a `thread_id`, and a later invocation with the same id continues from there.")
block("The sequence is:", ":::note Batched or per call", """The first `invoke` stops when the model requests `save_report`. With `version="v2"` it returns a `GraphOutput` whose `.interrupts` lists pending requests as plain dicts you can send to a web UI. The second `invoke` passes `Command(resume=...)` with one decision per gated call, by position. The file on disk has the reviewer's title, and the middleware tells the model a human changed the call so it does not "fix" it back. A `reject` decision instead produces an error-status tool message, "User rejected the tool call for `save_report` with reason: ...", and the model continues.

""")
para("By default (`interrupt_mode=\"batched\"`)", "By default (`interrupt_mode=\"batched\"`) there is one interrupt per model turn, answered with a `decisions` list. With `\"per_call\"`, each gated call gets its own interrupt, answered by interrupt id. The library's docstring says `per_call` is planned to become the default in the next major release.")
block("`InMemorySaver` dies with the process.", ":::warning Thread ids", """`InMemorySaver` dies with the process, and a web app approves in a different request, maybe on a different server. `langgraph-checkpoint-postgres` stores checkpoints in Postgres. I wrote `demo_pg_hitl.py` to pause in one process and resume in another; its essential lines are:

```python title="demo_pg_hitl.py (key lines)"
from langgraph.checkpoint.postgres import PostgresSaver

DB = "postgresql://postgres:postgres@localhost:5432/c32"
with PostgresSaver.from_conn_string(DB) as saver:
    saver.setup()  # creates the checkpoint tables once; safe to repeat
    agent = build_agent(model, checkpointer=saver)
    # "start": agent.invoke(ask, config, context=ctx, version="v2")
    # "resume": agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}),
    #                        config, context=ctx, version="v2")
```

```console title="Terminal"
$ uv run python demo_pg_hitl.py start
waiting for approval: ['save_report']
$ uv run python demo_pg_hitl.py resume
Saved reports/u-42/pokhara-weekly.md
Report saved.
```

The second process rebuilt the agent from code, found the pending call in Postgres by `thread_id`, and executed it on approval. Keep checkpoints in the application's database (Atlas's `atlas`), never in the warehouse the agent queries. Chapter 33 covers checkpointers properly.

""")
para("Anyone who knows a `thread_id`", "Anyone who knows a `thread_id` can resume that conversation through your API. Generate ids server-side, store them with the owner, and check ownership before every resume (Chapter 37).")
para("Atlas gets its first agent.", "Move the modules into the AI service, where the canon expects them:")
para("In the service, `PULSE_READER_URL`", "There, `PULSE_READER_URL` points at the `pulse` warehouse with the same `pulse_reader` grants, and the model comes from `llm.get_chat_model()`. Chapter 33 wraps the agent in the Atlas LangGraph; `POST /v1/agent` arrives in Chapter 40. The agent's behavior gets CI tests that need no key:")
s=s.replace("\nThe agent's own behavior gets regression tests that run in CI without a key:\n","")
block("## Common pitfalls and best practices", "## Key takeaways", """## Common pitfalls and best practices

- **Letting tool exceptions kill the run.** Wrap tools with a `@wrap_tool_call` guard (or `ToolErrorMiddleware`) that turns *expected* errors into error `ToolMessage`s so the model can recover; let real bugs raise.
- **Trusting the system prompt as a security control.** "Never modify data" is a hope. Enforce it with a least-privilege role, a read-only transaction and parsed validation.
- **Validating SQL with string checks.** `startswith("SELECT")` misses stacked statements, writing CTEs and side-effecting functions. Parse with `sqlglot` and run what you validated.
- **Putting identity in tool arguments.** The model fills arguments, so the user can influence them. Pass user id and role through `context`.
- **No budget, or one nobody notices.** Set model and tool call limits, choose `exit_behavior` deliberately, and log when limits fire.
- **Dumping whole tables into the context.** Every result is resent on every later step. Cap rows and characters and tell the model to aggregate in SQL.
- **Using an agent where a workflow would do.** If the steps never change, write them in code.
- **Testing only against the live model.** Scripted fakes make plumbing and guardrail tests free and deterministic; use evaluation sets (Chapter 35) for judgment.

""")
para("1. **Add a `top_polluted_days` tool.**", "1. **Add a `top_polluted_days` tool.** Write `top_polluted_days(city: str, month: int, n: int = 5)` over `daily_city_stats`, validating `city` against `cities` and the ranges of `month` and `n` in Python, with bound parameters. Add it to `build_agent` and write a scripted-model test with an invalid city. *Done when:* the invalid city yields an error `ToolMessage` naming the valid cities, and a valid call returns at most `n` rows.")
para("2. **A groundedness check", "2. **A groundedness check.** Write `check_grounded(result) -> list[float]` returning every value in `structured_response.figures` that appears in no `tool` message of the run, then wrap it in an `@after_agent` middleware that logs a warning. Hint: format figures the way Postgres prints them. *Done when:* a run quoting 255.3 passes and one quoting 260.0 is flagged.")
para("3. **Approve expensive queries.**", "3. **Gate expensive queries.** Write `explain_cost(sql)` using `EXPLAIN (FORMAT JSON)` on the validated query. Then either block costly queries for viewers in a `@wrap_tool_call` middleware, or add a `run_heavy_sql` tool gated by `HumanInTheLoopMiddleware` for analysts, and argue in a comment which suits Atlas better. *Done when:* a cheap query runs, a self-join on `readings` is blocked or paused, and offline tests cover both paths.")
para("You have now seen every guardrail", "Here are all the analyst's guardrails together; no single one is sufficient.")
