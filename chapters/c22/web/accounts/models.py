from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        VIEWER = "viewer", "Viewer"
        ANALYST = "analyst", "Analyst"
        ADMIN = "admin", "Admin"

    role = models.CharField(max_length=16, choices=Role, default=Role.VIEWER)

    @property
    def is_analyst(self) -> bool:
        return self.role in {self.Role.ANALYST, self.Role.ADMIN}
