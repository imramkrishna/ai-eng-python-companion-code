"""Minimal stand-in for the Atlas settings built in Chapters 21-23."""

import os
from pathlib import Path

from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-not-secret")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost").split(",")

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "accounts",
    "documents",
]
AUTH_USER_MODEL = "accounts.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "Asia/Kathmandu"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "atlas"),
        "USER": os.environ.get("POSTGRES_USER", "postgres"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "postgres"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

# --- Service discovery and background work: all from the environment ---
ATLAS_AI_URL = os.environ.get("ATLAS_AI_URL", "http://localhost:8001")
ATLAS_AI_SERVICE_TOKEN = os.environ.get("ATLAS_AI_SERVICE_TOKEN", "dev-service-token")

CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND", "redis://localhost:6379/0"
)
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_TIME_LIMIT = 300
CELERY_TASK_SOFT_TIME_LIMIT = 240
CELERY_RESULT_EXPIRES = 60 * 60 * 24

CELERY_BEAT_SCHEDULE = {
    "requeue-stale-documents": {
        "task": "documents.tasks.requeue_stale_documents",
        "schedule": float(os.environ.get("ATLAS_REQUEUE_EVERY_S", 300)),
    },
    "nightly-usage-report": {
        "task": "documents.tasks.usage_report",
        "schedule": crontab(hour=2, minute=15),  # 02:15 in CELERY_TIMEZONE
    },
}
CELERY_TIMEZONE = TIME_ZONE
