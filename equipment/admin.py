"""Административный интерфейс оборудования."""
from django.contrib import admin

from issuances.admin import EquipmentIssuanceInline

from .models import Equipment


@admin.register(Equipment)
class EquipmentAdmin(admin.ModelAdmin):
    list_display = (
        "inventory_number", "name", "status", "is_available", "is_under_repair"
    )
    list_display_links = ("name",)
    list_editable = ("status",)
    search_fields = ("name", "=inventory_number")
    list_filter = ("status", "is_available", "is_under_repair")
    ordering = ("inventory_number", "pk")
    list_per_page = 20
    readonly_fields = ("slug", "is_under_repair")
    inlines = [EquipmentIssuanceInline]
