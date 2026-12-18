from django.urls import path
from . import views, pwa96, creator994

app_name = "core"
urlpatterns = [
    path("", views.home, name="home"),
    path("about/creator/", creator994.about_creator, name="about_creator"),
    path("manifest.webmanifest", pwa96.manifest, name="pwa_manifest"),
    path("sw.js", pwa96.worker, name="pwa_worker"),
    path("install/", pwa96.install, name="pwa_install"),
]
