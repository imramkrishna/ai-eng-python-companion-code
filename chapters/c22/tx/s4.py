from chat.models import Message
from documents.models import Document

runbook = Document.objects.get(title="pipeline-runbook")
cited = Message.objects.filter(citations__contains=[{"document_id": runbook.pk}])
cited.count()

Message.objects.filter(citations__0__score__gte=0.8).count()

Message.objects.filter(role="assistant").values_list("citations", flat=True)[0]

print(str(cited.query).split("WHERE")[1][:70])
