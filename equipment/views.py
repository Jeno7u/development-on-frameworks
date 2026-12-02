"""Веб-представления оборудования из SQLite."""
from contextlib import closing

from django.shortcuts import render
from django.utils.timezone import localdate

from db.database import QUERIES, get_connection

from .forms import AvailabilitySearchForm, InventorySearchForm


def equipment_list(request):
    """Показать каталог или результаты поиска по инвентарному номеру."""
    form = InventorySearchForm(request.GET)
    items = []
    inventory_number = None
    if form.is_valid():
        inventory_number = form.cleaned_data["inventory_number"]
        with closing(get_connection(read_only=True)) as connection:
            if inventory_number is None:
                items = connection.execute(
                    QUERIES["equipment_list"]
                ).fetchall()
            else:
                items = connection.execute(
                    QUERIES["equipment_by_inventory"], (inventory_number,)
                ).fetchall()
    context = {
        "equipment_items": items,
        "form": form,
        "is_filtered": inventory_number is not None,
    }
    return render(
        request,
        "equipment/equipment_list.html",
        context,
    )


def equipment_detail(request, equipment_id):
    """Показать карточку оборудования или ответ 404."""
    with closing(get_connection(read_only=True)) as connection:
        item = connection.execute(
            QUERIES["equipment_detail"], (str(equipment_id),)
        ).fetchone()
    return render(
        request,
        "equipment/equipment_detail.html",
        {"item": item, "is_available": bool(item and item["is_available"])},
        status=404 if item is None else 200,
    )


def equipment_availability(request):
    """Найти свободные позиции и выделить случаи с неизвестным возвратом."""
    today = localdate()
    form = AvailabilitySearchForm(
        request.GET if "date" in request.GET else {"date": today.isoformat()}
    )
    context = {"form": form}
    if form.is_valid():
        selected_date = form.cleaned_data["date"]
        with closing(get_connection(read_only=True)) as connection:
            items = connection.execute(
                QUERIES["availability_on_date"],
                (selected_date.isoformat(), today.isoformat()),
            ).fetchall()
        available = []
        unknown = []
        for item in items:
            if item["availability_status"] == "available":
                available.append(item)
            else:
                unknown.append(item)
        context.update(
            selected_date=selected_date, available=available, unknown=unknown
        )
    return render(request, "equipment/equipment_availability.html", context)
