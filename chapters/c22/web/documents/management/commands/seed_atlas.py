from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from chat.models import Conversation, Message
from documents.models import Document

DOC_TITLES = [
    "employee-handbook",
    "pipeline-runbook",
    "aqi-guide",
    "api-usage-policy",
    "incident-2025-03-sensor-outage",
    "data-dictionary",
    "security-policy",
]


class Command(BaseCommand):
    help = "Create demo users, documents and conversations for Atlas."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--docs-dir", type=Path, default=Path("../data/docs"))

    @transaction.atomic
    def handle(self, *args, docs_dir: Path, **options) -> None:
        Message.objects.all().delete()
        Conversation.objects.all().delete()
        Document.objects.all().delete()
        User.objects.filter(username__in=["asha", "bikash", "chandra"]).delete()

        asha = User.objects.create_user(
            "asha", password="correct-horse-42", role=User.Role.ANALYST
        )
        bikash = User.objects.create_user(
            "bikash", password="correct-horse-42", role=User.Role.VIEWER
        )
        User.objects.create_user(
            "chandra", password="correct-horse-42", role=User.Role.ADMIN
        )
        for i, title in enumerate(DOC_TITLES):
            path = docs_dir / f"{title}.md"
            text = path.read_text() if path.exists() else f"# {title}\n"
            owner = asha if i % 3 else bikash
            doc = Document(owner=owner, title=title, status=Document.Status.READY)
            doc.file.save(f"{title}.md", ContentFile(text.encode()), save=True)

        runbook = Document.objects.get(title="pipeline-runbook")
        for n in range(1, 6):
            conv = Conversation.objects.create(owner=asha, title=f"Question {n}")
            conv.documents.set(Document.objects.filter(owner=asha)[:2])
            for turn in range(3):
                Message.objects.create(
                    conversation=conv, role=Message.Role.USER, content="Why?"
                )
                Message.objects.create(
                    conversation=conv,
                    role=Message.Role.ASSISTANT,
                    content="Because of the runbook.",
                    citations=[
                        {"document_id": runbook.pk, "chunk": turn, "score": 0.81}
                    ],
                )
        self.stdout.write(
            f"users={User.objects.count()} documents={Document.objects.count()} "
            f"conversations={Conversation.objects.count()} "
            f"messages={Message.objects.count()}"
        )
