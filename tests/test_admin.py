"""Проверки административных списков, действий и прав."""
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from equipment.models import Equipment
from issuances.models import Issuance

pytestmark = pytest.mark.usefixtures("django_database")


class IssuanceAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_pr7_data", stdout=StringIO())
        users = get_user_model().objects
        cls.admin = users.create_superuser("admin")
        cls.viewer = users.create_user("viewer", is_staff=True)
        group = Group.objects.create(name="Наблюдатели")
        group.permissions.add(Permission.objects.get(codename="view_issuance"))
        cls.viewer.groups.add(group)

    def test_staff_permissions(self):
        url = reverse("admin:issuances_issuance_changelist")
        self.assertRedirects(
            self.client.get(url), f"/admin/login/?next={url}"
        )
        self.client.force_login(self.viewer)
        response = self.client.get(url)
        self.assertContains(response, "Выдачи")
        self.assertNotContains(response, "Отменить активные выдачи")
        self.assertEqual(self.client.post(
            reverse("admin:issuances_issuance_change", args=[1]), {}
        ).status_code, 403)
        self.assertEqual(self.client.get(
            reverse("admin:equipment_equipment_changelist")
        ).status_code, 403)

    def test_search_filter_and_inlines(self):
        self.client.force_login(self.admin)
        url = reverse("admin:issuances_issuance_changelist")
        response = self.client.get(
            url, {"q": "Иванов", "status__exact": "active"}
        )
        self.assertEqual(
            [row.pk for row in response.context["cl"].result_list], [1]
        )
        for route, expected in (
            ("admin:equipment_equipment_change", "Иванов Иван Иванович"),
            ("admin:issuances_employee_change", "Ноутбук Lenovo ThinkPad"),
        ):
            response = self.client.get(reverse(route, args=[1]))
            self.assertContains(response, expected)
            self.assertContains(
                response, reverse("admin:issuances_issuance_change", args=[1])
            )
        item = Equipment.objects.get(pk=1)
        view_on_site = reverse(
            "admin:view_on_site",
            args=[ContentType.objects.get_for_model(Equipment).pk, item.pk],
        )
        self.assertRedirects(
            self.client.get(view_on_site),
            f"http://testserver{item.get_absolute_url()}",
        )

    def test_bulk_actions_preserve_completed_issuances(self):
        self.client.force_login(self.admin)
        url = reverse("admin:issuances_issuance_changelist")
        for action, expected in (
            ("cancel_issuances", Issuance.Status.CANCELLED),
            ("restore_issuances", Issuance.Status.ACTIVE),
        ):
            response = self.client.post(url, {
                "action": action, "_selected_action": [1, 2], "index": "0",
            })
            self.assertEqual(response.status_code, 302)
            self.assertEqual(Issuance.objects.get(pk=1).status, expected)
            self.assertEqual(
                Issuance.objects.get(pk=2).status, Issuance.Status.COMPLETED
            )

    def test_create_update_and_delete_in_admin(self):
        self.client.force_login(self.admin)
        fields = {
            "equipment": 3,
            "employee": 2,
            "issue_date": "2026-09-20",
            "status": Issuance.Status.ACTIVE,
        }
        response = self.client.post(
            reverse("admin:issuances_issuance_add"), fields
        )
        self.assertEqual(response.status_code, 302)
        issuance = Issuance.objects.active().get(equipment_id=3)
        fields.update(
            status=Issuance.Status.COMPLETED, return_date="2026-09-21"
        )
        response = self.client.post(
            reverse("admin:issuances_issuance_change", args=[issuance.pk]),
            fields,
        )
        self.assertEqual(response.status_code, 302)
        issuance.refresh_from_db()
        self.assertEqual(issuance.status, Issuance.Status.COMPLETED)
        response = self.client.post(
            reverse("admin:issuances_issuance_delete", args=[issuance.pk]),
            {"post": "yes"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Issuance.objects.filter(pk=issuance.pk).exists())
