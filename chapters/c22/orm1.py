import os, sys, django
sys.path.insert(0, "/home/claude/work/c22/web")
os.environ["DJANGO_SETTINGS_MODULE"]="atlas_web.settings"; os.environ["POSTGRES_DB"]="c22"
django.setup()
from django.db import connection, reset_queries
from django.db.models import Q, F, Count, Max
from django.conf import settings
settings.DEBUG=True
from documents.models import Document
from chat.models import Conversation, Message
from accounts.models import User
qs = Document.objects.filter(status="ready")
print(type(qs).__name__, len(connection.queries))
print(qs.query)
titles = [d.title for d in qs]
print(len(connection.queries))
print(qs.filter(owner__username="asha").exclude(title__startswith="api").values_list("title", flat=True))
print(Document.objects.filter(Q(title__icontains="policy") | Q(status="failed")).count())
print(list(User.objects.annotate(n_docs=Count("documents")).order_by("username").values("username","n_docs")))
print(Message.objects.aggregate(total=Count("id"), last=Max("created_at")))
