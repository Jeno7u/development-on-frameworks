"""Проверки публичных форм выдачи и загрузки фотографии."""
from datetime import date
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from equipment.models import Equipment
from issuances.models import Issuance

pytestmark = pytest.mark.usefixtures("django_database")


class IssuanceFormTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_pr7_data", stdout=StringIO())

    def setUp(self):
        today = patch("issuances.forms.timezone.localdate",
                      return_value=date(2026, 12, 2))
        today.start()
        self.addCleanup(today.stop)
        self.create = reverse("issuances:create")
        self.data = {
            "equipment": 2, "employee": 1, "issue_date": "2026-12-02",
            "note": "Служебная выдача", "status": "cancelled",
        }

    def test_create_uses_post_and_server_sets_status(self):
        response = self.client.get(self.create)
        self.assertFalse(response.context["form"].is_bound)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertEqual(Issuance.objects.count(), 2)

        response = self.client.post(self.create, self.data, follow=True)
        issuance = Issuance.objects.active().get(equipment_id=2)
        self.assertEqual(issuance.note, "Служебная выдача")
        self.assertContains(response, "Выдача создана.")
        self.assertContains(response, "Служебная выдача")

    def test_invalid_missing_and_past_dates_are_field_errors(self):
        for value in ("", "2026-02-31", "2026-12-01"):
            with self.subTest(value=value):
                response = self.client.post(
                    self.create, {**self.data, "issue_date": value}
                )
                self.assertIn("issue_date", response.context["form"].errors)
        self.assertEqual(Issuance.objects.count(), 2)

    def test_active_issuance_blocks_even_if_it_started_before_input_date(self):
        response = self.client.post(self.create, {**self.data, "equipment": 1})
        self.assertContains(response, "Оборудование занято на выбранную дату.")
        self.assertTrue(response.context["form"].non_field_errors())
        self.assertEqual(Issuance.objects.count(), 2)

    def test_edit_excludes_current_issuance_and_preserves_its_pk(self):
        url = reverse("issuances:edit", args=[1])
        response = self.client.get(url)
        self.assertContains(response, 'value="2026-09-15"')
        response = self.client.post(url, {
            **self.data, "equipment": 1, "issue_date": "2026-09-15",
        })
        self.assertRedirects(response, reverse("issuances:detail", args=[1]))
        self.assertEqual(Issuance.objects.count(), 2)
        self.assertEqual(Issuance.objects.get(pk=1).note, "Служебная выдача")
        self.assertEqual(self.client.get(
            reverse("issuances:edit", args=[999])
        ).status_code, 404)

    def test_cancel_requires_csrf_and_post_and_frees_the_equipment(self):
        client = Client(enforce_csrf_checks=True)
        cancel = reverse("issuances:cancel", args=[1])
        detail = reverse("issuances:detail", args=[1])

        self.assertEqual(client.get(cancel).status_code, 405)
        self.assertEqual(client.post(cancel).status_code, 403)
        self.assertEqual(client.post(self.create, self.data).status_code, 403)
        self.assertEqual(client.post(
            reverse("issuances:edit", args=[1]), self.data
        ).status_code, 403)
        self.assertTrue(Issuance.objects.active().filter(pk=1).exists())
        available = reverse("equipment:available")
        self.assertNotContains(
            client.get(available, {"date": "2026-12-02"}), "Ноутбук Lenovo"
        )

        client.get(detail)
        csrf = client.cookies["csrftoken"].value
        response = client.post(cancel, {"csrfmiddlewaretoken": csrf})
        self.assertRedirects(response, detail)
        self.assertTrue(Issuance.objects.cancelled().filter(pk=1).exists())
        self.assertContains(
            client.get(available, {"date": "2026-12-02"}), "Ноутбук Lenovo"
        )
        self.assertEqual(self.client.post(cancel).status_code, 404)
        response = self.client.post(self.create, {**self.data, "equipment": 1})
        self.assertEqual(response.status_code, 302)


class EquipmentPhotoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_pr7_data", stdout=StringIO())

    def test_photo_multipart_upload_and_display(self):
        item = Equipment.objects.get(pk=2)
        url = reverse("equipment:photo", args=[item.slug])
        self.assertContains(self.client.get(url), "multipart/form-data")
        content = BytesIO()
        Image.new("RGB", (18, 12), "blue").save(content, format="PNG")
        image = SimpleUploadedFile(
            "photo.png", content.getvalue(), "image/png"
        )
        with TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            response = self.client.post(url, {"image": image})
            self.assertRedirects(response, item.get_absolute_url())
            item.refresh_from_db()
            self.assertTrue(Path(item.image.path).is_file())
            self.assertContains(
                self.client.get(item.get_absolute_url()), item.image.url
            )
            response = self.client.post(url)
            self.assertIn("image", response.context["form"].errors)

    def test_rejects_non_image(self):
        item = Equipment.objects.get(pk=2)
        file = SimpleUploadedFile("photo.png", b"no image", "image/png")
        response = self.client.post(
            reverse("equipment:photo", args=[item.slug]), {"image": file}
        )
        self.assertIn("image", response.context["form"].errors)
        item.refresh_from_db()
        self.assertFalse(item.image)
