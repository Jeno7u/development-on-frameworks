"""Проверка регистрации, восстановления пароля и изоляции аккаунтов."""

import re
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from issuances.models import Issuance

pytestmark = pytest.mark.usefixtures("django_database")
PASSWORD = "T3st-password-for-user-421"


class UserFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("import_pr7_data", stdout=StringIO())
        model = get_user_model()
        cls.alice = model.objects.create_user(
            "alice", email="alice@example.com", password=PASSWORD, name="Алиса"
        )
        cls.bob = model.objects.create_user(
            "bob", email="bob@example.com", password=PASSWORD
        )
        Issuance.objects.filter(pk=1).update(owner=cls.alice)
        Issuance.objects.filter(pk=2).update(owner=cls.bob)

    def test_registration_profile_and_password_change(self):
        signup = reverse("users:signup")
        fields = {
            "username": "new-user",
            "name": "Новое имя",
            "email": "new@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
            "is_superuser": "true",
        }
        self.assertRedirects(
            self.client.post(signup, fields), reverse("users:signup_done")
        )
        user = get_user_model().objects.get(username="new-user")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertFalse(
            self.client.post(signup, fields).context["form"].is_valid()
        )
        self.client.login(username=user.username, password=PASSWORD)
        self.assertRedirects(
            self.client.post(
                reverse("users:profile_edit"),
                {
                    "name": "Изменённое имя",
                    "email": "changed@example.com",
                    "username": "alice",
                    "is_staff": "true",
                },
            ),
            reverse("users:profile"),
        )
        user.refresh_from_db()
        self.assertEqual(user.username, "new-user")
        self.assertFalse(user.is_staff)
        self.assertContains(
            self.client.get(reverse("users:profile")), "Изменённое имя"
        )
        response = self.client.post(
            reverse("users:password_change"),
            {
                "old_password": PASSWORD,
                "new_password1": PASSWORD + "new",
                "new_password2": PASSWORD + "new",
            },
        )
        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD + "new"))
        self.assertContains(
            self.client.get(reverse("users:profile")), "Изменённое имя"
        )
        self.client.post(reverse("logout"))
        self.assertRedirects(
            self.client.get("/issuances/"), "/accounts/login/?next=/issuances/"
        )

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
    )
    def test_password_reset_link_is_single_use(self):
        reset = reverse("users:password_reset")
        self.assertEqual(
            self.client.post(reset, {"email": self.alice.email}).status_code,
            302,
        )
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(
            r"http://testserver(/accounts/reset/\S+)", mail.outbox[0].body
        ).group(1)
        response = self.client.get(link)
        self.assertEqual(response.status_code, 302)
        set_password = response["Location"]
        self.assertEqual(
            self.client.post(
                set_password,
                {
                    "new_password1": PASSWORD + "reset",
                    "new_password2": PASSWORD + "reset",
                },
            ).status_code,
            302,
        )
        self.alice.refresh_from_db()
        self.assertTrue(self.alice.check_password(PASSWORD + "reset"))
        self.assertContains(Client().get(link), "Ссылка недействительна")

    def test_two_accounts_and_guest_isolation(self):
        guest = Client()
        for url in ("/issuances/", "/issuances/1/", "/issuances/1/edit/"):
            self.assertEqual(guest.get(url).status_code, 302)
        self.assertEqual(guest.get("/equipment/").status_code, 200)
        self.assertEqual(guest.get("/issuances/statistics/").status_code, 200)
        self.client.force_login(self.alice)
        self.assertEqual(self.client.get("/issuances/1/").status_code, 200)
        for url in ("/issuances/2/", "/issuances/2/edit/"):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(
            self.client.post("/issuances/2/cancel/").status_code, 404
        )
        response = self.client.get(
            "/issuances/", {"status": "", "owner": self.bob.pk}
        )
        self.assertEqual(
            [row["id"] for row in response.context["issuances"]], [1]
        )
        self.client.force_login(self.bob)
        response = self.client.get("/issuances/", {"status": ""})
        self.assertEqual(
            [row["id"] for row in response.context["issuances"]], [2]
        )

    def test_group_permissions_and_context(self):
        call_command("setup_user_groups", stdout=StringIO())
        group = Group.objects.get(name="Менеджеры выдач")
        self.alice.groups.add(group)
        fresh = get_user_model().objects.get(pk=self.alice.pk)
        self.assertTrue(fresh.has_perm("issuances.change_issuance"))
        self.assertTrue(fresh.has_perm("issuances.cancel_issuance"))
        self.client.force_login(fresh)
        self.assertContains(self.client.get("/"), "Менеджер")
        self.alice.groups.remove(group)
        self.assertNotContains(self.client.get("/"), "Менеджер")
