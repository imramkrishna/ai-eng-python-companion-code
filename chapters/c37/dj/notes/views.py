"""Vulnerable and fixed views side by side. Local demo only."""

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Note


@login_required
def search_bad(request: HttpRequest) -> JsonResponse:
    q = request.GET.get("q", "")
    # VULNERABLE: raw() runs whatever SQL string it is given
    notes = Note.objects.raw(
        f"SELECT * FROM notes_note WHERE owner_id = {request.user.pk} "
        f"AND title ILIKE '%%{q}%%'"
    )
    return JsonResponse({"titles": [n.title for n in notes]})


@login_required
def search(request: HttpRequest) -> JsonResponse:
    q = request.GET.get("q", "")
    notes = Note.objects.raw(
        "SELECT * FROM notes_note WHERE owner_id = %s AND title ILIKE %s",
        [request.user.pk, f"%{q}%"],
    )
    return JsonResponse({"titles": [n.title for n in notes]})


@csrf_exempt  # VULNERABLE: any site can make a logged-in browser call this
@login_required
@require_POST
def change_email_bad(request: HttpRequest) -> HttpResponse:
    request.user.email = request.POST["email"]
    request.user.save(update_fields=["email"])
    return HttpResponse(f"email set to {request.user.email}")


@login_required
@require_POST
def change_email(request: HttpRequest) -> HttpResponse:
    request.user.email = request.POST["email"]
    request.user.save(update_fields=["email"])
    return HttpResponse(f"email set to {request.user.email}")


@require_POST
def login_view(request: HttpRequest) -> HttpResponse:
    user = authenticate(
        request,
        username=request.POST.get("username"),
        password=request.POST.get("password"),
    )
    if user is None:
        return HttpResponse("invalid credentials", status=401)
    login(request, user)  # rotates the session key and the CSRF token
    return HttpResponse("welcome")


@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    logout(request)  # deletes the session row and clears the cookie
    return HttpResponse("bye")


def home(request: HttpRequest) -> HttpResponse:
    return render(request, "notes/home.html", {"q": request.GET.get("q", "")})
