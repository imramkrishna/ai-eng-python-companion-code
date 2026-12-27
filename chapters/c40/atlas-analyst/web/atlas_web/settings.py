"""Walking-skeleton settings: only what the end-to-end path needs."""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]  # fail fast if missing
DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "accounts",
    "chat",
]
AUTH_USER_MODEL = "accounts.User"
ROOT_URLCONF = "atlas_web.urls"
MIDDLEWARE = ["django.middleware.common.CommonMiddleware"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("ATLAS_DB_NAME", "atlas"),
        "USER": "postgres",
        "PASSWORD": os.environ.get("ATLAS_DB_PASSWORD", "postgres"),
        "HOST": "localhost",
    }
}
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication"
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}
SIMPLE_JWT = {"ACCESS_TOKEN_LIFETIME": timedelta(minutes=15)}
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

ATLAS_AI_URL = os.environ.get("ATLAS_SERVICE_URL", "http://127.0.0.1:8001")
ATLAS_SERVICE_TOKEN = os.environ["ATLAS_AI_SERVICE_TOKEN"]
