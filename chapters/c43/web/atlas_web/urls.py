from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from pwa import views as pwa_views

urlpatterns = [
    path("manifest.webmanifest", pwa_views.manifest, name="manifest"),
    path("sw.js", pwa_views.service_worker, name="service-worker"),
    path("offline/", pwa_views.offline, name="offline"),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("chat/", RedirectView.as_view(url="/chat/1/"), name="chat-home"),
    path("chat/", include("chat.urls")),
]
