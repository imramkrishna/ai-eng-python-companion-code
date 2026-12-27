from django.urls import path

from . import views

app_name = "chat"

urlpatterns = [
    path("", views.conversation_list, name="list"),
    path("<int:pk>/", views.conversation_detail, name="detail"),
    path("<int:pk>/messages/", views.post_message, name="post"),
    path("messages/<int:pk>/stream/", views.stream_reply, name="stream"),
]
