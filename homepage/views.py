"""Представления главной страницы и страницы ошибки."""
from django.shortcuts import render


def index(request):
    """Показать главную страницу сервиса."""
    return render(request, "homepage/index.html")


def page_not_found(request, exception):
    """Вернуть оформленную страницу для неизвестного URL."""
    return render(
        request,
        "404.html",
        status=404,
    )
