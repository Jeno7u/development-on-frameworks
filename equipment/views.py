"""Каталог оборудования и поиск по истории выдач."""
import re

from django.db.models import Exists, OuterRef
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_http_methods

from issuances.models import Issuance

from .forms import (
    AvailabilitySearchForm,
    EquipmentPhotoForm,
    InventorySearchForm,
)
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


def equipment_detail(request, equipment_id=None, slug=None):
    """Показать карточку оборудования или ответ 404."""
    lookup = {"pk": equipment_id} if slug is None else {"slug": slug}
    try:
        item = Equipment.objects.get(**lookup)
    except Equipment.DoesNotExist:
        item = None
    return render(
        request,
        "equipment/equipment_detail.html",
        {"item": item, "is_available": bool(item and item.is_available)},
        status=404 if item is None else 200,
    )


@require_http_methods(["GET", "POST"])
def equipment_photo(request, slug):
    """Загрузить фотографию для существующей позиции каталога."""
    item = get_object_or_404(Equipment, slug=slug)
    is_post = request.method == "POST"
    form = EquipmentPhotoForm(
        request.POST if is_post else None,
        request.FILES if is_post else None,
        instance=item,
    )
    if is_post and form.is_valid():
        item = form.save(commit=False)
        item.save(update_fields=["image"])
        messages.success(request, "Фотография сохранена.")
        return redirect(item.get_absolute_url())
    return render(
        request, "equipment/equipment_photo.html",
        {"form": form, "item": item},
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
        related = Issuance.objects.filter(equipment_id=OuterRef("pk"))
        occupied = related.occupying_on(selected_date)
        items = Equipment.objects.exclude(Exists(occupied)).order_by(
            "inventory_number", "pk"
        )
        if historical:
            items = items.annotate(
                availability_unknown=Exists(related.completed().filter(
                    issue_date__lte=selected_date, return_date__isnull=True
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
