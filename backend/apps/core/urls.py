from django.urls import path

from . import views

urlpatterns = [
    # Friendly root health URL; detailed probes remain available below.
    path("", views.live, name="health-root"),
    path("live", views.live, name="health-live"),
    path("ready", views.ready, name="health-ready"),
]
