# hook
para("That is an agent:", "That is an agent: a language model running in a loop, choosing which tool to call next until it decides it is done. Agents are easy to demo and fail in new ways: they loop forever, call tools with arguments you never anticipated, and will eventually try anything a tool allows. This chapter builds the loop by hand, rebuilds it with LangChain's `create_agent`, and spends as much time on guardrails as on capabilities. The result is the first piece of Atlas Analyst: a read-only text-to-SQL agent over the Pulse warehouse.")
para("The RAG pipeline from Chapter 30", "The RAG pipeline from Chapter 30 cannot help: these answers are not written in any document. They must be *computed* from 43,800 hourly rows. The team wants an assistant that reads the schema, writes a query, notices when it got something wrong and tries again: a model that does not just answer but *acts*.")
# workflows
para("The difference is not academic.", "A workflow is predictable, cheap and easy to test. An agent adapts: if a query fails because the column is `pm25_mean`, not `pm25`, it reads the error and fixes the query. That flexibility costs latency, money and predictability.")
para("A useful rule: start with the simplest", "Start with the simplest thing that works. Reach for an agent when the *path* to the answer depends on what the system discovers along the way, as when exploring an unfamiliar schema. Text-to-SQL fits because its actions are reads, so a wrong step costs a second query rather than a corrupted table, provided reads are all it can do.")
# manual loop bullets
block("Every line of `run_agent` is load-bearing:", "The model name comes from the environment.",
"""Every line of `run_agent` is load-bearing:

- **The assistant message goes back into history**, including its `tool_calls`. The API rejects a `tool` message whose `tool_call_id` matches no earlier call, so forgetting this line causes a 400 error on the second turn.
- **One result per call, matched by id.** A model can request several tools in one reply; each gets its own `tool` message.
- **Two exits.** A reply without tool calls is the final answer: the natural exit. `max_steps` is yours: without it, a model that keeps calling tools runs until your bill stops it.
- **Errors are data, not exceptions.** `execute_tool` turns bad JSON, unknown tools, validation failures and database errors into strings, so the model can read "column pm25 does not exist" and fix its query. This self-correction is half the value of an agent.

""")
para("The model name comes from the environment.", "The model name comes from the environment: model names change several times a year, so configure them rather than hard-coding them.")
para("You can test this loop for real", "You can test this loop without an API key. The OpenAI SDK sends requests through `httpx`, and `httpx.MockTransport` (Chapter 9) lets a function play the server. The script replays four canned replies: describe a table, query a wrong column, query the right one, answer. The SQL really executes.")
para("The model replies are scripted, but", "The replies are scripted, but everything on our side is real: the SDK serialized the requests, Postgres ran the queries, and the wrong column produced a genuine error that reached the \"model\" as a tool message. Each step adds an assistant and a tool message to the history, which is why agents get slower and costlier with every step.")
