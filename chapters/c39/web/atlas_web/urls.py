from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("chat/", include("chat.urls")),
    path("documents/", include("documents.urls")),
    path("api/v1/auth/token/", TokenObtainPairView.as_view(), name="token"),
]
