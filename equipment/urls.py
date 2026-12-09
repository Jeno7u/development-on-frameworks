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
        views.EquipmentDetailView.as_view(),
        name="detail",
    ),
    path("<slug:slug>/", views.EquipmentDetailView.as_view(), name="by-slug"),
]
