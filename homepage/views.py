"""Представления главной страницы и страницы ошибки."""
from django.shortcuts import render
from django.views.generic import TemplateView

from equipment_service.views import DataMixin


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    title_page = "Главная"


def page_not_found(request, exception):
    """Вернуть оформленную страницу для неизвестного URL."""
    return render(
        request,
        "404.html",
        status=404,
    )
