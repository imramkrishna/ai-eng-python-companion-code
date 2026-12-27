from django.conf import settings
from django.db import models
from django.urls import reverse


class Document(models.Model):
    class Status(models.TextChoices):
        UPLOADED = "uploaded"
        PROCESSING = "processing"
        READY = "ready"
        FAILED = "failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents"
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to="documents/%Y/%m/")
    status = models.CharField(
        max_length=12, choices=Status, default=Status.UPLOADED, db_index=True
    )
    chunk_count = models.PositiveIntegerField(null=True, blank=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.title} ({self.status})"

    @property
    def is_settled(self) -> bool:
        return self.status in {self.Status.READY, self.Status.FAILED}

    def get_absolute_url(self) -> str:
        return reverse("documents:list")
