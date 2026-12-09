from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Создать группу менеджеров с правами Django Admin."

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Менеджеры выдач")
        permissions = Permission.objects.filter(
            content_type__app_label="issuances",
            codename__in=[
                "view_issuance",
                "change_issuance",
                "cancel_issuance",
            ],
        )
        group.permissions.add(*permissions)
        self.stdout.write("Группа «Менеджеры выдач» настроена.")
