"""Load the Pulse Labs handbook docs for one user. Run inside `manage.py shell`."""

from pathlib import Path

from django.core.files import File

from accounts.models import User
from documents.models import Document

DOCS_DIR = Path("../data/docs")

owner, _ = User.objects.get_or_create(
    username="ram", defaults={"role": User.Role.ANALYST, "is_staff": True}
)
for path in sorted(DOCS_DIR.glob("*.md")):
    title = path.stem.replace("-", " ").capitalize()
    if Document.objects.filter(owner=owner, title=title).exists():
        continue  # safe to run twice
    with path.open("rb") as fh:
        doc = Document(owner=owner, title=title)
        doc.file.save(path.name, File(fh), save=True)
    print(f"{doc.pk:>2}  {doc.title:<36} {doc.file.name}")
