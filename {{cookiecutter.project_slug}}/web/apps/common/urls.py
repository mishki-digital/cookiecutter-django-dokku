from django.urls import path

from . import views

urlpatterns = [
    path("kitchen/", views.kitchen_sink, name="kitchen_sink"),
]