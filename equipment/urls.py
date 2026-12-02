"""Маршруты страниц оборудования."""
from django.urls import path

from . import views

app_name = "equipment"

urlpatterns = [
    path("", views.equipment_list, name="list"),
    path("available/", views.equipment_availability, name="available"),
    path("<slug:slug>/photo/", views.equipment_photo, name="photo"),
    path(
        "<int:equipment_id>/",
        views.equipment_detail,
        name="detail",
    ),
    path("<slug:slug>/", views.equipment_detail, name="by-slug"),
]
