from django.urls import path

from .consumers import DocumentStatusConsumer

websocket_urlpatterns = [
    path("ws/documents/", DocumentStatusConsumer.as_asgi()),
]
