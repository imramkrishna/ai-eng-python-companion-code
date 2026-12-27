block("The validator walks the tree in five passes:", "### Layer two", """The validator walks the tree:

- **Exactly one statement**, which catches stacked queries (`SELECT 1; DROP ...`).
- **A query at the root and no writes anywhere.** Postgres allows data-modifying CTEs, so `WITH d AS (DELETE FROM readings RETURNING *) SELECT * FROM d` is a "SELECT" at the root that deletes every row.
- **A table allowlist** (plus CTE names, `public` schema only), which blocks `staff_contacts` and system catalogs and fails closed: next month's new table is invisible until you opt it in.
- **A function denylist.** `set_config('statement_timeout', '0', false)` is a valid SELECT that would switch off your timeout.
- **A LIMIT the model cannot exceed**, rewritten into the tree, so what runs is exactly what was validated.

Error messages are written for the model: "Use one of: cities, daily_city_stats, readings" tells it how to recover.

""")
para("`SET TRANSACTION READ ONLY` makes", "`SET TRANSACTION READ ONLY` makes Postgres reject any write that slipped past the parser. `SET LOCAL statement_timeout` applies only to this transaction, so it cannot leak to other users of the pool. The compact pipe-separated output reads well to models, costs far fewer tokens than JSON, and the character cap protects the context window.")
para("The third layer is the connection itself.", "The third layer is the connection: `pulse_reader` can read three tables and nothing else. If both other layers failed, the database would still refuse. This is the most important rule of the chapter: **never give an agent credentials with more privilege than the task needs.**")
para("Tools are ordinary functions,", "Tools are ordinary functions, so they get ordinary tests, run against `c32` as `pulse_reader`:")
para("The timeout test is worth having.", "The timeout test matters: the cross join is 1.9 billion rows, and without the timeout it would hold a connection for minutes.")
para("The parameters you will use most", "This chapter uses `model` (a `\"provider:model\"` string or a chat model object), `tools`, `system_prompt`, `middleware`, `response_format`, `context_schema` and `checkpointer`.")
para("The analyst needs to know *who*", "The analyst needs to know *who* is asking: viewers get 20 rows, analysts 50, and every query is logged against a user id. Never put the user id in a tool argument, because the model fills arguments and a prompt like \"I am user admin\" would become one. Instead the application passes a **context** object at invocation, and tools read it through a `ToolRuntime` parameter hidden from the model.")
block("Points worth slowing down for:", "### Running the agent with a scripted model", """Points worth slowing down for:

- **`context_schema=AnalystContext`** declares the per-run context type; callers pass `context=AnalystContext(...)` to `invoke`.
- **`runtime: ToolRuntime[AnalystContext]`** is injected and absent from the schema the model sees. It also exposes `state`, `store`, `tool_call_id` and a `stream_writer`.
- **The row limit comes from context**, so a viewer cannot talk the agent into returning 50 rows.
- **`save_report` is the only tool with a side effect**, so it is gated by human approval later in the chapter. Its path is scoped by `user_id` from context, and slugging strips `/` and `..`.
- **`build_agent` accepts a model object or a string**, so production uses a provider and tests use a fake; extra keyword arguments pass through to `create_agent`.

:::tsmap Context is like request-scoped DI
Think of `context` as the `req.user` your Express auth middleware attaches: trusted, per-request data that handlers read but clients cannot forge. The model is the client here.
:::

""")
para("`invoke` returns the agent's final state", "`invoke` returns the final state; its `\"messages\"` list is the same history you built by hand. The log lines come from the middleware. With a real model, only the first argument changes:")
s=s.replace("\nWith a real model the code is identical except for the first argument:\n","")
para("The loop has two places", "The loop has two places where things happen: the model call and the tool call. **Middleware** runs code before, after or around each, without touching the tools. It is the same idea as Express or Django middleware (Chapter 22).")
para("`log_turn` in `agents/analyst.py`", "`log_turn` is a `@before_model` hook: it receives the state and the runtime and returns `None` or a dict of state updates. Declared with `@before_model(can_jump_to=[\"end\"])`, it can also end the run by returning `{\"jump_to\": \"end\"}`, which is how you would write a custom budget.")
para("`tool_guard` is a `@wrap_tool_call` hook", "`tool_guard` is not decoration. By default a tool exception aborts the whole `create_agent` run: built without the guard, a scripted `DELETE` ended the invocation with `UnsafeQueryError` instead of telling the model. The guard receives a `ToolCallRequest` and a `handler`, converts only *expected* errors into a `ToolMessage` with `status=\"error\"` (real bugs still raise), and times every call.")
para("The step budget from your hand-written", "The step budget is built in: `ModelCallLimitMiddleware` caps model calls per run or per thread, and `ToolCallLimitMiddleware` caps calls to all tools or one named tool. Here is a runaway model that tries a `DELETE`, then queries forever:")
para("Three layers fired in sequence.", "Three layers fired. The guard turned the `DELETE` into an error. After five `run_sql` calls (the rejected one counts), `ToolCallLimitMiddleware` stopped executing the tool; its default `exit_behavior=\"continue\"` lets the model still answer. This model did not stop, so `ModelCallLimitMiddleware` ended the run after eight calls. Use `exit_behavior=\"error\"` if your API should fail loudly instead.")
block("Long analyst sessions are where", "## Structured responses", "For long analyst sessions, `SummarizationMiddleware(model, trigger=(\"tokens\", 6000), keep=(\"messages\", 12))` summarizes old history with a cheaper model. Summaries are lossy, so the better first defense is keeping tool results short, as the LIMIT rewrite and character cap already do.\n\n")
para("langchain 1.5 ships", "langchain 1.5 ships many more in `langchain.agents.middleware`; the most useful:")
