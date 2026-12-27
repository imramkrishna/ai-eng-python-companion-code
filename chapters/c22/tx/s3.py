from django.db import IntegrityError, transaction
from django.db.models import F, Max
from accounts.models import User
from chat.models import Conversation, Message
from documents.models import Document

asha = User.objects.get(username="asha")
conv = Conversation.objects.create(owner=asha, title="Why did PM2.5 spike?")
conv.pk is not None

msg = conv.messages.create(role="user", content="Why did PM2.5 spike in March?")
conv.messages.count()

Conversation.objects.filter(pk=conv.pk).update(title="March PM2.5 spike")
conv.refresh_from_db()
conv.title

Conversation.objects.annotate(last_msg=Max("messages__created_at")).filter(
    last_msg__gt=F("created_at")
).count()

conv.delete()

try:
    with transaction.atomic():
        c = Conversation.objects.create(owner=asha, title="Draft")
        Document.objects.create(owner=asha, title="aqi-guide", file="x.md")
except IntegrityError as exc:
    print(type(exc).__name__, "->", str(exc).splitlines()[0][:60])
...

Conversation.objects.filter(title="Draft").exists()
