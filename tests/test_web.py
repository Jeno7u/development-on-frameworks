"""Тесты маршрутов, шаблонов и статики Django-приложения."""
from unittest.mock import patch

from django.contrib.staticfiles import finders
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse

from homepage import views as homepage_views


class WebPagesTests(SimpleTestCase):
    """Проверка базового цикла URL -> view -> response."""

    def setUp(self):
        """Создать тестовый HTTP-клиент."""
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

    @patch("equipment.views.load_equipment", return_value=[])
    def test_empty_equipment_list(self, mocked_load):
        response = self.client.get("/equipment/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Оборудование не добавлено")
        mocked_load.assert_called_once_with()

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
