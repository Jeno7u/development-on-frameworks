"""Административный интерфейс сотрудников и выдач."""
from django.contrib import admin, messages

from .models import Employee, Issuance


class IssuanceInline(admin.TabularInline):
    model = Issuance
    extra = 0
    max_num = 0
    can_delete = False
    show_change_link = True
    ordering = ("-issue_date", "-pk")


class EquipmentIssuanceInline(IssuanceInline):
    fk_name = "equipment"
    fields = ("employee", "issue_date", "status", "return_date")
    readonly_fields = ("employee",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("employee")


class EmployeeIssuanceInline(IssuanceInline):
    fk_name = "employee"
    fields = ("equipment", "issue_date", "status", "return_date")
    readonly_fields = ("equipment",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("equipment")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "email")
    search_fields = ("name", "email")
    ordering = ("name", "pk")
    list_per_page = 20
    inlines = [EmployeeIssuanceInline]


@admin.register(Issuance)
class IssuanceAdmin(admin.ModelAdmin):
    list_display = (
        "id", "equipment", "employee", "owner", "issue_date", "status",
        "return_date",
    )
    list_display_links = ("id", "equipment")
    list_filter = ("status", "issue_date")
    search_fields = ("equipment__name", "=equipment__inventory_number",
                     "employee__name", "employee__email")
    ordering = ("-issue_date", "-pk")
    list_per_page = 20
    list_select_related = ("equipment", "employee", "owner")
    readonly_fields = ("owner",)
    date_hierarchy = "issue_date"
    autocomplete_fields = ("equipment", "employee")
    actions = ("cancel_issuances", "restore_issuances")

    @admin.action(
        permissions=["cancel"], description="Отменить активные выдачи"
    )
    def cancel_issuances(self, request, queryset):
        count = queryset.active().update(status=Issuance.Status.CANCELLED)
        self.message_user(request, f"Отменено: {count}.", messages.SUCCESS)

    def has_cancel_permission(self, request):
        return request.user.has_perm("issuances.cancel_issuance")

    @admin.action(permissions=["change"], description="Вернуть в активные")
    def restore_issuances(self, request, queryset):
        count = queryset.cancelled().update(status=Issuance.Status.ACTIVE)
        self.message_user(request, f"Активировано: {count}.", messages.SUCCESS)
