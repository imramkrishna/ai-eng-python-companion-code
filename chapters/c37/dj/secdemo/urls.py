from django.urls import path

from notes import views

urlpatterns = [
    path("", views.home),
    path("login/", views.login_view),
    path("logout/", views.logout_view),
    path("notes/search-bad/", views.search_bad),
    path("notes/search/", views.search),
    path("account/email-bad/", views.change_email_bad),
    path("account/email/", views.change_email),
]
