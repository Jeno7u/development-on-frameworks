"""Веб-представления выдач из JSON-хранилища ПР3."""
from django.shortcuts import render

from models.issuances import find_issuance_by_id
from storage import load_employees, load_equipment, load_issuances


def _load_issuance_data():
    """Загрузить выдачи вместе со связанными объектами."""
    equipment_items = load_equipment()
    employees = load_employees()
    return load_issuances(equipment_items, employees)


def issuance_list(request):
    """Показать список выдач оборудования."""
    context = {
        "issuances": _load_issuance_data(),
    }
    return render(
        request,
        "issuances/issuance_list.html",
        context,
    )


def issuance_detail(request, issuance_id):
    """Показать карточку выдачи или ответ 404."""
    issuance = find_issuance_by_id(
        _load_issuance_data(),
        issuance_id,
    )
    context = {
        "issuance": issuance,
    }
    return render(
        request,
        "issuances/issuance_detail.html",
        context,
        status=404 if issuance is None else 200,
    )
