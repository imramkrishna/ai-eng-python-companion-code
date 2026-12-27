#!from django.conf import settings
settings.DEBUG = True

from django.db import connection, reset_queries
from chat.models import Conversation

def render_inbox(conversations):
    rows = []
    for c in conversations:
        docs = ", ".join(d.title for d in c.documents.all())
        rows.append(f"{c.owner.username} | {c.title} | {docs}")
    return rows

reset_queries()
rows = render_inbox(Conversation.objects.all())
len(connection.queries)

for q in connection.queries[:3]:
    print(q["sql"][:72])
...

reset_queries()
qs = Conversation.objects.select_related("owner").prefetch_related("documents")
rows = render_inbox(qs)
len(connection.queries)

for q in connection.queries:
    print(q["sql"][:72])
...

rows[0]
