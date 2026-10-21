"""Веб-представления оборудования из JSON-хранилища ПР3."""
from django.shortcuts import render

from models.equipment import find_equipment_by_id
from models.issuances import is_equipment_available
from storage import load_equipment


def equipment_list(request):
    """Показать список оборудования."""
    context = {
        "equipment_items": load_equipment(),
    }
    return render(
        request,
        "equipment/equipment_list.html",
        context,
    )


def equipment_detail(request, equipment_id):
    """Показать карточку оборудования или ответ 404."""
    equipment_items = load_equipment()
    item = find_equipment_by_id(equipment_items, equipment_id)
    context = {
        "item": item,
        "is_available": (
            is_equipment_available(item)
            if item is not None
            else False
        ),
    }
    return render(
        request,
        "equipment/equipment_detail.html",
        context,
        status=404 if item is None else 200,
    )
