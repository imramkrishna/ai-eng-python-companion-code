from django.conf import settings
from django.db import models
from django.db.models import Q
from django.urls import reverse


class Document(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded", "Uploaded"
        PROCESSING = "processing", "Processing"
        READY = "ready", "Ready"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="documents/%Y/%m/")
    status = models.CharField(
        max_length=16, choices=Status, default=Status.UPLOADED, db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "-created_at"], name="doc_owner_recent_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "title"], name="doc_unique_title_per_owner"
            ),
            models.CheckConstraint(
                condition=~Q(title=""), name="doc_title_not_empty"
            ),
        ]
        permissions = [("reprocess_document", "Can re-run document ingestion")]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("documents:detail", args=[self.pk])
