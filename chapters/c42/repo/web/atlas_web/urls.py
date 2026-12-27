from django.contrib import admin
from django.http import JsonResponse
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Stand-in for the DRF router of Chapter 23 in this stripped-down repo.
    path("api/v1/documents/", lambda r: JsonResponse({"detail": "auth"}, status=401)),
]
