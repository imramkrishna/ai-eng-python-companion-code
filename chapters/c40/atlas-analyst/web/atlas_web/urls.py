from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView

from chat import views

urlpatterns = [
    path("api/v1/auth/token/", TokenObtainPairView.as_view()),
    path("api/v1/conversations/", views.create_conversation),
    path("api/v1/conversations/<int:pk>/messages/", views.post_message),
]
