from django.urls import path
from . import views, pwa96

app_name = "core"
urlpatterns = [
    path("", views.home, name="home"),
    path("manifest.webmanifest", pwa96.manifest, name="pwa_manifest"),
    path("sw.js", pwa96.worker, name="pwa_worker"),
    path("install/", pwa96.install, name="pwa_install"),
]
