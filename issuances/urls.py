"""Маршруты страниц выдач."""
from django.urls import path

from . import views

app_name = "issuances"

urlpatterns = [
    path("", views.issuance_list, name="list"),
    path(
        "<int:issuance_id>/",
        views.issuance_detail,
        name="detail",
    ),
]
