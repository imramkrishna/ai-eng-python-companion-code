import pytest
from django.contrib.auth.models import Group, Permission
from django.urls import reverse

from accounts.models import User

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get(reverse("documents:list"))
    assert response.status_code == 302
    assert response.url == "/accounts/login/?next=/documents/"


def test_login_sets_a_hardened_session_cookie(client, make_user):
    make_user("asha")
    response = client.post(
        reverse("accounts:login"), {"username": "asha", "password": PASSWORD}
    )
    assert response.status_code == 302
    cookie = response.cookies["sessionid"]
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"


def test_users_cannot_see_each_others_documents(client, make_user, make_document):
    asha, bikash = make_user("asha"), make_user("bikash")
    doc = make_document(asha, "aqi-guide")
    client.force_login(bikash)
    assert client.get(doc.get_absolute_url()).status_code == 404
    client.force_login(asha)
    assert client.get(doc.get_absolute_url()).status_code == 200


def test_admin_role_sees_every_document(client, make_user, make_document):
    doc = make_document(make_user("asha"), "aqi-guide")
    client.force_login(make_user("chandra", role=User.Role.ADMIN))
    assert client.get(doc.get_absolute_url()).status_code == 200


def test_reprocess_requires_permission_via_group(client, make_user, make_document):
    asha = make_user("asha", role=User.Role.ANALYST)
    doc = make_document(asha, "aqi-guide")
    url = reverse("documents:reprocess", args=[doc.pk])
    client.force_login(asha)
    assert client.post(url).status_code == 403

    analysts, _ = Group.objects.get_or_create(name="analysts")
    analysts.permissions.add(Permission.objects.get(codename="reprocess_document"))
    asha.groups.add(analysts)
    assert client.post(url).status_code == 302


def test_logout_requires_post(client, make_user):
    client.force_login(make_user("asha"))
    assert client.get(reverse("accounts:logout")).status_code == 405
    assert client.post(reverse("accounts:logout")).status_code == 302
