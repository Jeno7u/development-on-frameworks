from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from issuances.models import Issuance
from .models import User


class OwnedIssuanceInline(admin.TabularInline):
    model = Issuance
    fk_name = "owner"
    extra = 0
    max_num = 0
    can_delete = False
    fields = ("equipment", "employee", "issue_date", "status")
    readonly_fields = fields
    show_change_link = True

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("equipment", "employee")
        )


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "name", "email", "is_staff", "is_active")
    search_fields = ("username", "name", "email")
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("name",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("name", "email")}),
    )
    inlines = [OwnedIssuanceInline]
