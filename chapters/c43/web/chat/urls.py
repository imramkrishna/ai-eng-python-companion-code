from django.urls import path

from . import views

app_name = "chat"
urlpatterns = [
    path("<int:pk>/", views.conversation_detail, name="detail"),
    path("<int:pk>/stream/", views.stream_answer, name="stream"),
    path("messages/<int:pk>/feedback/", views.message_feedback, name="feedback"),
]
