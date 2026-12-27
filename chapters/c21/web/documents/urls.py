from django.urls import path

from . import views

app_name = "documents"

urlpatterns = [
    path("", views.DocumentListView.as_view(), name="list"),
    path("upload/", views.DocumentCreateView.as_view(), name="upload"),
    path("search/", views.search, name="search"),
    path("<int:pk>/", views.DocumentDetailView.as_view(), name="detail"),
    path("<int:pk>/status.json", views.document_status, name="status"),
    path("<int:year>/<int:month>/", views.month_archive, name="month"),
]
