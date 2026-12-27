from agents.analyst_pai import AnalystDeps, analyst
from agents.scripted import call, scripted
from pydantic_ai import UsageLimitExceeded, UsageLimits

from agents import sql_tools

loop = scripted(*[call("list_tables") for _ in range(20)])  # a model that never stops
deps = AnalystDeps(user_id="user-42", engine=sql_tools.make_reader_engine())

with analyst.override(model=loop):
    try:
        analyst.run_sync(
            "Tables?", deps=deps, usage_limits=UsageLimits(request_limit=3)
        )
    except UsageLimitExceeded as exc:
        print(f"{type(exc).__name__}: {str(exc).split('. ')[0]}")

bad_sql = scripted(*[call("run_sql", sql="DROP TABLE cities") for _ in range(6)])
with analyst.override(model=bad_sql):
    try:
        analyst.run_sync("Drop it", deps=deps)
    except Exception as exc:
        print(f"{type(exc).__name__}: {str(exc).split('. ')[0]}")
