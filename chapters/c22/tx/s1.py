#!from django.conf import settings
settings.DEBUG = True

from django.db import connection, reset_queries
from django.db.models import Count, F, Max, Q
from documents.models import Document

ready = Document.objects.filter(status=Document.Status.READY)

len(connection.queries)

print(ready.query)

titles = [d.title for d in ready]

len(connection.queries)

ready.filter(owner__username="asha").exclude(title__startswith="aqi")

Document.objects.filter(Q(title__icontains="policy") | ~Q(status="ready")).count()

Document.objects.values("owner__username").annotate(n=Count("id")).order_by("-n")

Document.objects.aggregate(total=Count("id"), newest=Max("created_at"))
