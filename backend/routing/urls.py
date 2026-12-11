from django.urls import path

from .views import RoutesView, health

urlpatterns = [
    path("health/", health),
    path("routes/", RoutesView.as_view()),
]
