"""Маршруты страниц выдач."""
from django.urls import path

from . import views

app_name = "issuances"

urlpatterns = [
    path("", views.issuance_list, name="list"),
    path("statistics/", views.issuance_statistics, name="statistics"),
    path(
        "<int:issuance_id>/",
        views.issuance_detail,
        name="detail",
    ),
]
