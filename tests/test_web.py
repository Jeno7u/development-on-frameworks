"""Тесты маршрутов, шаблонов и статики Django-приложения."""

from datetime import date
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from equipment.models import Equipment
from homepage import views as homepage_views
from issuances.models import Issuance

pytestmark = pytest.mark.usefixtures("django_database")


class WebPagesTests(TestCase):
    """Проверка базового цикла URL -> view -> response."""

    @classmethod
    def setUpTestData(cls):
        call_command("import_pr7_data", stdout=StringIO())
        cls.account = get_user_model().objects.create_user("web-user")
        Issuance.objects.update(owner=cls.account)

    def setUp(self):
        self.client.force_login(self.account)

    def test_homepage(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Сервис учета оборудования")
        self.assertContains(response, "bootstrap@5.3.3")
        self.assertTemplateUsed(response, "base.html")
        self.assertTemplateUsed(response, "homepage/index.html")

    def test_equipment_list(self):
        response = self.client.get("/equipment/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ноутбук Lenovo ThinkPad")
        self.assertContains(response, "Всего оборудования: 3")
        self.assertTemplateUsed(
            response,
            "equipment/equipment_list.html",
        )

    def test_equipment_detail(self):
        response = self.client.get("/equipment/1/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "10001")
        self.assertContains(response, "Выдано")
        self.assertTemplateUsed(
            response,
            "equipment/equipment_detail.html",
        )

    def test_equipment_slug_and_legacy_detail(self):
        item = Equipment.objects.get(pk=1)
        url = item.get_absolute_url()
        self.assertEqual(url, "/equipment/noutbuk-lenovo-thinkpad-1/")
        self.assertContains(self.client.get(url), "Ноутбук Lenovo ThinkPad")
        self.assertContains(self.client.get("/equipment/1/"), item.name)
        self.assertContains(self.client.get("/equipment/"), url)

    def test_missing_equipment(self):
        response = self.client.get("/equipment/999/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "Оборудование не найдено",
            status_code=404,
        )

    def test_issuance_list(self):
        with self.assertNumQueries(8):
            response = self.client.get("/issuances/", {"status": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Иванов Иван Иванович")
        self.assertContains(response, "Активно")
        self.assertContains(response, "Возвращено")
        self.assertTemplateUsed(
            response,
            "issuances/issuance_list.html",
        )

    def test_issuance_detail(self):
        with self.assertNumQueries(5):
            response = self.client.get("/issuances/1/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Выдача №1")
        self.assertContains(response, "ivanov@example.com")
        self.assertTemplateUsed(
            response,
            "issuances/issuance_detail.html",
        )

    def test_missing_issuance(self):
        response = self.client.get("/issuances/999/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "Выдача не найдена",
            status_code=404,
        )

    @override_settings(DEBUG=False)
    def test_custom_404_page(self):
        response = self.client.get("/nonexistent/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "404 - страница не найдена",
            status_code=404,
        )
        self.assertTemplateUsed(response, "404.html")

    def test_named_urls(self):
        self.assertEqual(reverse("homepage:index"), "/")
        self.assertEqual(reverse("equipment:list"), "/equipment/")
        self.assertEqual(
            reverse("equipment:detail", args=[1]),
            "/equipment/1/",
        )
        self.assertEqual(reverse("issuances:list"), "/issuances/")
        self.assertEqual(
            reverse("issuances:detail", args=[1]),
            "/issuances/1/",
        )

    def test_empty_equipment_list(self):
        Issuance.objects.all().delete()
        Equipment.objects.all().delete()
        response = self.client.get("/equipment/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Оборудование не добавлено")

    def test_inventory_filter(self):
        response = self.client.get("/equipment/", {"inventory_number": 10002})
        self.assertContains(response, "Монитор Dell 24")
        self.assertNotContains(response, "Ноутбук Lenovo ThinkPad")
        response = self.client.get("/equipment/", {"inventory_number": 999})
        self.assertContains(response, "По этому номеру ничего не найдено")
        response = self.client.get("/equipment/", {"inventory_number": "abc"})
        self.assertIn("inventory_number", response.context["form"].errors)

    def test_active_issuances(self):
        response = self.client.get("/issuances/", {"active": "1"})
        self.assertContains(response, "Иванов Иван Иванович")
        self.assertNotContains(response, "Возвращено")

    def test_equipment_name_search(self):
        response = self.client.get("/equipment/", {"q": "ноутбук"})
        self.assertContains(response, "Ноутбук Lenovo ThinkPad")
        self.assertNotContains(response, "Монитор Dell 24")
        response = self.client.get(
            "/equipment/", {"q": "ноутбук", "inventory_number": "10002"}
        )
        self.assertContains(response, "Оборудование не найдено")

    def test_combined_issuance_filters(self):
        url = reverse("issuances:list")
        filters = {
            "q": "иванов",
            "date": "2026-09-15",
            "equipment": 1,
            "employee": 1,
            "active": 1,
        }
        response = self.client.get(url, filters)
        self.assertEqual(
            [item["id"] for item in response.context["issuances"]], [1]
        )
        filters["date"] = "2026-09-01"
        response = self.client.get(url, filters)
        self.assertContains(response, "Нет выдач по заданным условиям")
        response = self.client.get(url, {"q": "petrova@example.com"})
        self.assertContains(response, "Петрова Анна Сергеевна")

    def test_invalid_issuance_filters(self):
        response = self.client.get(
            "/issuances/",
            {"sort": "bad", "date": "2026-02-31", "employee": 55},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.context["form"].errors), {"sort", "date", "employee"}
        )

    def test_issuance_pagination_preserves_filters_and_sort(self):
        issue_date = date(2026, 9, 15)
        Issuance.objects.bulk_create(
            [
                Issuance(
                    equipment_id=1,
                    employee_id=1,
                    issue_date=issue_date,
                    owner=self.account,
                )
                for _ in range(10)
            ]
        )
        url = reverse("issuances:list")
        filters = {"active": 1, "equipment": 1, "sort": "oldest"}
        response = self.client.get(url, {**filters, "page": "not-a-number"})
        self.assertEqual(response.context["page_obj"].number, 1)
        self.assertEqual(response.context["issuances"][0]["id"], 1)
        self.assertContains(
            response, "?active=1&amp;equipment=1&amp;sort=oldest&amp;page=2"
        )
        response = self.client.get(url, {**filters, "page": 2})
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(len(response.context["issuances"]), 1)
        self.assertGreater(response.context["issuances"][0]["id"], 1)
        response = self.client.get(url, {"sort": "equipment", "status": ""})
        names = [
            obj["equipment_name"] for obj in response.context["issuances"]
        ]
        self.assertEqual(names[0], "Монитор Dell 24")

    def test_historical_availability(self):
        url = reverse("equipment:available")
        today = date(2026, 12, 2)
        with patch("equipment.views.localdate", return_value=today):
            response = self.client.get(url, {"date": "2026-09-15"})
            self.assertContains(response, "Принтер HP LaserJet")
            self.assertNotContains(response, "Ноутбук Lenovo ThinkPad")
            self.assertEqual(
                [item.pk for item in response.context["unknown"]], [2]
            )

            Issuance.objects.filter(pk=2).update(return_date=date(2026, 9, 10))
            response = self.client.get(url, {"date": "2026-09-09"})
            self.assertNotContains(response, "Монитор Dell 24")
            response = self.client.get(url, {"date": "2026-09-10"})
            self.assertContains(response, "Монитор Dell 24")
            self.assertFalse(response.context["unknown"])

    def test_invalid_availability_date(self):
        response = self.client.get(
            reverse("equipment:available"), {"date": "2026-02-31"}
        )
        self.assertIn("date", response.context["form"].errors)

    def test_cancelled_issuance_does_not_block_equipment(self):
        issue_date = date(2026, 9, 15)
        Issuance.objects.create(
            equipment_id=3,
            employee_id=2,
            issue_date=issue_date,
            status=Issuance.Status.CANCELLED,
            owner=self.account,
        )
        response = self.client.get(
            reverse("equipment:available"), {"date": issue_date.isoformat()}
        )
        self.assertContains(response, "Принтер HP LaserJet")
        self.assertNotContains(response, "Ноутбук Lenovo ThinkPad")
        filtered = self.client.get("/issuances/", {"status": "cancelled"})
        self.assertContains(filtered, "Принтер HP LaserJet")
        self.assertNotContains(filtered, "Возвращено")
        cancelled_count = (
            Issuance.objects.cancelled().for_date(issue_date).count()
        )
        self.assertEqual(cancelled_count, 1)

    def test_statistics_and_threshold(self):
        url = reverse("issuances:statistics")
        Issuance.objects.create(
            equipment_id=1,
            employee_id=1,
            issue_date=date(2026, 8, 1),
            status=Issuance.Status.CANCELLED,
            owner=self.account,
        )
        response = self.client.get(url)
        self.assertEqual(
            response.context["totals"],
            {"total": 3, "active": 1, "cancelled": 1, "completed": 1},
        )
        self.assertEqual(
            [row["issuance_count"] for row in response.context["equipment"]],
            [2, 1, 0],
        )
        self.assertContains(response, "Петрова Анна Сергеевна")
        response = self.client.get(url, {"minimum": 3})
        self.assertContains(
            response, "Сотрудники с таким количеством выдач не найдены"
        )
        self.assertNotContains(response, "Петрова Анна Сергеевна")

    def test_static_files_are_discoverable(self):
        self.assertIsNotNone(finders.find("homepage/css/style.css"))
        self.assertIsNotNone(finders.find("homepage/js/main.js"))
        self.assertIsNotNone(finders.find("homepage/img/logo.png"))

    def test_legacy_page_builder_removed(self):
        self.assertFalse(hasattr(homepage_views, "page"))
