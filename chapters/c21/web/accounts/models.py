from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Atlas user. Created before the first migrate so it can grow later."""

    class Role(models.TextChoices):
        VIEWER = "viewer", "Viewer"
        ANALYST = "analyst", "Analyst"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=16, choices=Role, default=Role.VIEWER)
