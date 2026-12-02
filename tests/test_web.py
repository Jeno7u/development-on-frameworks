"""Тесты маршрутов, шаблонов и статики Django-приложения."""
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.staticfiles import finders
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse

from db.database import get_connection
from db.import_json import import_json
from homepage import views as homepage_views


class WebPagesTests(SimpleTestCase):
    """Проверка базового цикла URL -> view -> response."""

    def setUp(self):
        """Создать отдельную базу для каждого теста."""
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        database = patch(
            "db.database.DATABASE_PATH", Path(temp_dir.name) / "test.sqlite"
        )
        database.start()
        self.addCleanup(database.stop)
        import_json()
        self.client = Client()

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

    def test_missing_equipment(self):
        response = self.client.get("/equipment/999/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(
            response,
            "Оборудование не найдено",
            status_code=404,
        )

    def test_issuance_list(self):
        response = self.client.get("/issuances/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Иванов Иван Иванович")
        self.assertContains(response, "Активно")
        self.assertContains(response, "Возвращено")
        self.assertTemplateUsed(
            response,
            "issuances/issuance_list.html",
        )

    def test_issuance_detail(self):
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
        with closing(get_connection()) as connection, connection:
            connection.execute("DELETE FROM issuances")
            connection.execute("DELETE FROM equipment")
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
        self.assertNotContains(response, "Петрова Анна Сергеевна")

    def test_historical_availability(self):
        url = reverse("equipment:available")
        today = date(2026, 12, 2)
        with patch("equipment.views.localdate", return_value=today):
            response = self.client.get(url, {"date": "2026-09-15"})
            self.assertContains(response, "Принтер HP LaserJet")
            self.assertNotContains(response, "Ноутбук Lenovo ThinkPad")
            self.assertEqual(
                [row["id"] for row in response.context["unknown"]], [2]
            )

            with closing(get_connection()) as connection, connection:
                connection.execute(
                    "UPDATE issuances SET return_date = ? WHERE id = ?",
                    ("2026-09-10", 2),
                )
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

    def test_statistics_and_threshold(self):
        url = reverse("issuances:statistics")
        response = self.client.get(url)
        self.assertEqual(tuple(response.context["totals"]), (2, 1, 1))
        self.assertEqual(
            [row["issuance_count"] for row in response.context["equipment"]],
            [1, 1, 0],
        )
        self.assertContains(response, "Петрова Анна Сергеевна")
        response = self.client.get(url, {"minimum": 2})
        self.assertContains(
            response, "Сотрудники с таким количеством выдач не найдены"
        )
        self.assertNotContains(response, "Петрова Анна Сергеевна")

    def test_static_files_are_discoverable(self):
        self.assertIsNotNone(
            finders.find("homepage/css/style.css")
        )
        self.assertIsNotNone(
            finders.find("homepage/js/main.js")
        )
        self.assertIsNotNone(
            finders.find("homepage/img/logo.png")
        )

    def test_legacy_page_builder_removed(self):
        self.assertFalse(hasattr(homepage_views, "page"))
