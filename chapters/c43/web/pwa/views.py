import json

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_GET


@require_GET
@cache_control(max_age=86400)
def manifest(request: HttpRequest) -> JsonResponse:
    data = {
        "id": "/",
        "name": "Atlas — Pulse Labs Assistant",
        "short_name": "Atlas",
        "description": "Ask questions about Pulse Labs documents and data.",
        "start_url": "/chat/?source=pwa",
        "scope": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#1d4ed8",
        "icons": [
            {
                "src": static("icons/atlas-192.png"),
                "sizes": "192x192",
                "type": "image/png",
            },
            {
                "src": static("icons/atlas-512.png"),
                "sizes": "512x512",
                "type": "image/png",
            },
            {
                "src": static("icons/atlas-maskable-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


@require_GET
@cache_control(no_cache=True)
def service_worker(request: HttpRequest) -> HttpResponse:
    context = {
        "cache_version": settings.PWA_CACHE_VERSION,
        "precache_json": json.dumps(
            [
                "/offline/",
                static("css/atlas.css"),
                static("js/chat.js"),
                static("js/register-sw.js"),
                static("vendor/htmx.min.js"),
                static("icons/atlas-192.png"),
            ]
        ),
    }
    return render(request, "pwa/sw.js", context, content_type="application/javascript")


@require_GET
def offline(request: HttpRequest) -> HttpResponse:
    return render(request, "pwa/offline.html")
