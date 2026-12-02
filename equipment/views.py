"""Каталог оборудования и поиск по истории выдач."""
import re

from django.db.models import Exists, OuterRef, Q
from django.shortcuts import render
from django.utils.timezone import localdate

from issuances.models import Issuance

from .forms import AvailabilitySearchForm, InventorySearchForm
from .models import Equipment


def equipment_list(request):
    """Показать каталог с фильтрами по номеру и названию."""
    form = InventorySearchForm(request.GET)
    items = Equipment.objects.none()
    is_filtered = False
    if form.is_valid():
        inventory_number = form.cleaned_data["inventory_number"]
        query = form.cleaned_data["q"]
        is_filtered = inventory_number is not None or bool(query)
        items = Equipment.objects.all().order_by("inventory_number", "pk")
        if inventory_number is not None:
            items = items.filter(inventory_number=inventory_number).order_by(
                "pk"
            )
        if query:
            items = items.filter(name__iregex=re.escape(query))
    return render(
        request,
        "equipment/equipment_list.html",
        {"equipment_items": items, "form": form, "is_filtered": is_filtered},
    )


def equipment_detail(request, equipment_id):
    """Показать карточку оборудования или ответ 404."""
    try:
        item = Equipment.objects.get(pk=equipment_id)
    except Equipment.DoesNotExist:
        item = None
    return render(
        request,
        "equipment/equipment_detail.html",
        {"item": item, "is_available": bool(item and item.is_available)},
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
        historical = selected_date < today
        issued_by_date = Issuance.objects.filter(
            equipment_id=OuterRef("pk"), issue_date__lte=selected_date
        )
        occupied = issued_by_date.filter(
            Q(is_returned=False) | Q(return_date__gt=selected_date)
        )
        items = Equipment.objects.exclude(Exists(occupied)).order_by(
            "inventory_number", "pk"
        )
        if historical:
            items = items.annotate(
                availability_unknown=Exists(issued_by_date.filter(
                    is_returned=True, return_date__isnull=True
                ))
            )
        available = []
        unknown = []
        for item in items:
            if historical and item.availability_unknown:
                unknown.append(item)
            else:
                available.append(item)
        context.update(
            selected_date=selected_date, available=available, unknown=unknown
        )
    return render(request, "equipment/equipment_availability.html", context)
