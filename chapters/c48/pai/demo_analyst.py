from agents.analyst_pai import AnalystDeps, analyst
from agents.scripted import call, final, scripted

from agents import sql_tools

SQL = (
    "SELECT city, round(avg(pm25_mean), 1) AS jan_pm25 FROM daily_city_stats "
    "WHERE date BETWEEN '2025-01-01' AND '2025-01-31' GROUP BY city ORDER BY 2 DESC"
)
model = scripted(
    call("describe_table", table="daily_city_stats"),
    call("run_sql", sql="DELETE FROM readings"),  # unsafe: becomes a retry prompt
    call("run_sql", sql=SQL),
    final(answer="Biratnagar was worst at 120.0 µg/m³.", queries=[SQL]),  # invented
    final(
        answer="Worst PM2.5 in January 2025: Biratnagar, 115.3 µg/m³.", queries=[SQL]
    ),
)
deps = AnalystDeps(user_id="user-42", engine=sql_tools.make_reader_engine())
with analyst.override(model=model):
    result = analyst.run_sync("Which city had the worst air in January?", deps=deps)

print(result.output.answer, f"({len(result.output.queries)} query)")
print(result.usage)
for message in result.all_messages():
    for part in message.parts:
        text = str(getattr(part, "content", None) or getattr(part, "args", ""))
        outcome = getattr(part, "outcome", "")
        print(f"{part.part_kind:12}{outcome:9}{text.splitlines()[0][:62]}")
