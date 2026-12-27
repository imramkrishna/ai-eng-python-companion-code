from django.contrib import admin
from django.urls import include, path

from documents.views import api_document_detail

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("documents/", include("documents.urls")),
    path("api/v1/documents/<int:pk>/", api_document_detail, name="api-document"),
]
