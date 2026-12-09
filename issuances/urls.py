"""Маршруты страниц выдач."""
from django.urls import path

from . import views

app_name = "issuances"

urlpatterns = [
    path("", views.IssuanceListView.as_view(), name="list"),
    path("new/", views.IssuanceCreateView.as_view(), name="create"),
    path("statistics/", views.issuance_statistics, name="statistics"),
    path(
        "<int:issuance_id>/edit/", views.IssuanceUpdateView.as_view(),
        name="edit",
    ),
    path("<int:issuance_id>/cancel/", views.issuance_cancel, name="cancel"),
    path(
        "<int:issuance_id>/",
        views.IssuanceDetailView.as_view(),
        name="detail",
    ),
]
