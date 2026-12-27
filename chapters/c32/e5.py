block("## Key takeaways", "## Hands-on exercises", """## Key takeaways

- An agent is an LLM in a loop that chooses tools; your code executes them and owns the stop conditions and budgets.
- The raw loop: send messages with tool schemas, execute each call, reply with one tool message per call id, stop on plain text or a step limit.
- Tool errors should become messages the model can read; that is what makes agents self-correcting.
- `create_agent` adds typed `@tool` functions, runtime `context`, middleware, structured responses and checkpointing.
- Human-in-the-loop needs a checkpointer and a `thread_id`; resume with `Command(resume=...)`, and use Postgres to survive restarts.
- Safety comes from layers the model cannot talk past: least privilege, read-only transactions, timeouts, parsed validation, allowlists and output caps.

""")
para("Atlas Analyst can now answer", "Atlas Analyst has a read-only SQL agent: three query tools, a human-approved `save_report`, role-aware limits from context, and 14 offline tests.")
para("The second process rebuilt", "The second process rebuilt the agent, found the pending call in Postgres by `thread_id`, and executed it on approval. Keep checkpoints in the application's database, never in the warehouse the agent queries.")
para("Start with the simplest thing", "Reach for an agent only when the *path* to the answer depends on what the system discovers along the way. Text-to-SQL fits: its actions are reads, so a wrong step costs a second query, provided reads are all it can do.")
