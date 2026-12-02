"""Маршруты страниц выдач."""
from django.urls import path

from . import views

app_name = "issuances"

urlpatterns = [
    path("", views.issuance_list, name="list"),
    path("new/", views.issuance_form, name="create"),
    path("statistics/", views.issuance_statistics, name="statistics"),
    path("<int:issuance_id>/edit/", views.issuance_form, name="edit"),
    path("<int:issuance_id>/cancel/", views.issuance_cancel, name="cancel"),
    path(
        "<int:issuance_id>/",
        views.issuance_detail,
        name="detail",
    ),
]
