"""Installable CineStreak shell. Never cache authenticated responses."""
from pathlib import Path
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.http import require_safe

@require_safe
def manifest(request):
    data = {
        "id": "/", "name": "CineStreak", "short_name": "CineStreak",
        "description": "Discover. Watch. Connect.", "start_url": reverse("core:home"),
        "scope": "/", "display": "standalone", "background_color": "#101015",
        "theme_color": "#101015", "lang": "en",
        "icons": [
            {"src": static("core/pwa/icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": static("core/pwa/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": static("core/pwa/maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    response = JsonResponse(data, content_type="application/manifest+json")
    response["Cache-Control"] = "no-cache"
    return response

@require_safe
def worker(request):
    source = Path(__file__).resolve().parent / "static/core/pwa/sw96.js"
    response = HttpResponse(source.read_text(encoding="utf-8"), content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "no-cache, must-revalidate"
    response["Service-Worker-Allowed"] = "/"
    return response

@require_safe
def install(request):
    return render(request, "core/install96.html")
