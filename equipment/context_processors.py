"""Общий контекст страниц сервиса."""
from django.utils.functional import SimpleLazyObject

from .models import Equipment


def equipment_context(request):
    return {
        "site_name": "Сервис учета оборудования",
        "equipment_total": SimpleLazyObject(Equipment.objects.count),
    }
