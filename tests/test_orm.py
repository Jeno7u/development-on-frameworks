"""Проверки переноса данных и операций Django ORM."""
from datetime import date
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import TestCase

from equipment.models import Equipment
from issuances.models import Employee, Issuance

pytestmark = pytest.mark.usefixtures("django_database")


class ImportTests(TestCase):
    def test_import_preserves_ids_and_links_and_can_be_repeated(self):
        call_command("import_pr7_data", stdout=StringIO())
        call_command("import_pr7_data", stdout=StringIO())
        self.assertEqual(Equipment.objects.count(), 3)
        self.assertEqual(Employee.objects.count(), 2)
        self.assertEqual(
            list(Issuance.objects.order_by("pk").values_list(
                "pk", "equipment_id", "employee_id", "issue_date",
                "status", "return_date",
            )),
            [(1, 1, 1, date(2026, 9, 15), "active", None),
             (2, 2, 2, date(2026, 9, 1), "completed", None)],
        )

    def test_conflict_rolls_back_import(self):
        Employee.objects.create(
            pk=1, name="Другой сотрудник", email="local@example.com"
        )
        with self.assertRaisesMessage(CommandError, "Конфликт данных"):
            call_command("import_pr7_data", stdout=StringIO())
        self.assertFalse(Equipment.objects.exists())
        self.assertFalse(Issuance.objects.exists())
        self.assertEqual(Employee.objects.get(pk=1).email, "local@example.com")


class ModelTests(TestCase):
    def setUp(self):
        self.equipment = Equipment.objects.create(
            name="Тестовое оборудование", inventory_number=123, status="Ремонт"
        )
        self.employee = Employee.objects.create(
            name="Тестовый сотрудник", email="test@example.com"
        )

    def test_crud_and_protected_relations(self):
        issuance = Issuance.objects.create(
            equipment=self.equipment, employee=self.employee,
            issue_date=date(2026, 11, 1),
        )
        persisted = Issuance.objects.select_related(
            "equipment", "employee"
        ).get(pk=issuance.pk)
        self.assertEqual(persisted.equipment, self.equipment)
        self.assertEqual(persisted.employee, self.employee)
        self.assertEqual(self.equipment.issuances.get(), issuance)
        self.assertEqual(self.employee.issuances.get(), issuance)

        persisted.status = Issuance.Status.COMPLETED
        persisted.return_date = date(2026, 11, 2)
        persisted.save(update_fields=["status", "return_date"])
        issuance.refresh_from_db()
        self.assertEqual(issuance.status, Issuance.Status.COMPLETED)
        self.assertEqual(issuance.return_date, date(2026, 11, 2))
        with self.assertRaises(ProtectedError):
            self.equipment.delete()
        with self.assertRaises(ProtectedError):
            self.employee.delete()

        issuance_id = issuance.pk
        issuance.delete()
        self.assertFalse(Issuance.objects.filter(pk=issuance_id).exists())
        self.equipment.delete()
        self.employee.delete()

    def test_slug_is_stable_and_database_updates_repair_flag(self):
        original = self.equipment.slug
        self.assertTrue(original.isascii())
        self.assertTrue(self.equipment.is_under_repair)
        self.equipment.name = "Другое название"
        self.equipment.status = "Рабочее"
        self.equipment.save()
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.slug, original)
        self.assertFalse(self.equipment.is_under_repair)

    def test_return_cannot_precede_issue(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Issuance.objects.create(
                equipment=self.equipment, employee=self.employee,
                issue_date=date(2026, 11, 2),
                status=Issuance.Status.COMPLETED,
                return_date=date(2026, 11, 1),
            )
