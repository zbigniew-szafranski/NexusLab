"""Smoke tests of the main paths (written for the library upgrade: Django 5.2, django-allauth 65).
Run: python manage.py test --settings=config.settings.test"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.gratka.models import UserConfig
from apps.subscriptions.models import UserSubscription

User = get_user_model()
GRATKA = {"HTTP_HOST": "gratka.nexuslab.pl"}
PASSWORD = "Bezpieczne-Haslo-2026"


def make_user(email="jan@example.com", **extra):
    return User.objects.create_user(username=email.split("@")[0], email=email, password=PASSWORD, **extra)


class AuthTests(TestCase):
    def test_login_page_renders(self):
        r = self.client.get("/accounts/login/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'name="login"')
        self.assertContains(r, 'name="password"')

    def test_signup_is_closed(self):
        r = self.client.get("/accounts/signup/")
        self.assertRedirects(r, "/accounts/login/", fetch_redirect_response=False)

    def test_login_by_email_then_logout(self):
        make_user()
        r = self.client.post("/accounts/login/", {"login": "jan@example.com", "password": PASSWORD})
        self.assertEqual(r.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post("/accounts/logout/")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_is_rejected(self):
        make_user()
        r = self.client.post("/accounts/login/", {"login": "jan@example.com", "password": "zle-haslo"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_reset_sends_email(self):
        make_user()
        r = self.client.post("/accounts/password/reset/", {"email": "jan@example.com"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["jan@example.com"])


class GratkaTests(TestCase):
    def test_new_user_gets_trial(self):
        user = make_user()
        self.assertTrue(UserSubscription.objects.get(user=user).has_access)

    def test_dashboard_requires_login(self):
        r = self.client.get("/", **GRATKA)
        self.assertEqual(r.status_code, 302)
        self.assertIn("/accounts/login/", r["Location"])

    def test_dashboard_and_saving_criteria(self):
        user = make_user()
        self.client.force_login(user)
        self.assertEqual(self.client.get("/", **GRATKA).status_code, 200)
        r = self.client.post("/zapisz/", {"lokalizacja": UserConfig._meta.get_field("lokalizacja").choices[0][0]
                                          if UserConfig._meta.get_field("lokalizacja").choices else "Poznań",
                                          "cena_min": 100000, "cena_max": 500000,
                                          "metraz_min": 30, "metraz_max": 80, "balkon": "on"}, **GRATKA)
        self.assertIn(r.status_code, (200, 302))
        self.assertTrue(UserConfig.objects.filter(user=user, cena_max=500000).exists())

    def test_expired_trial_blocks_dashboard(self):
        user = make_user()
        UserSubscription.objects.filter(user=user).update(trial_end=timezone.now() - timedelta(days=1))
        self.client.force_login(user)
        r = self.client.get("/", **GRATKA)
        self.assertEqual(r.status_code, 302)
        self.assertIn("/subskrypcja/wygaslo/", r["Location"])


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class WebsiteTests(TestCase):
    def test_public_pages(self):
        for path in ("/", "/uslugi/", "/polityka-prywatnosci/", "/robots.txt", "/sitemap.xml",
                     "/realizacje/flowmail/", "/realizacje/zamowienia-b2b/", "/realizacje/zamawianie-posilkow/"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/cennik/", **GRATKA).status_code, 200)

    def test_contact_form_sends_email_and_honeypot_does_not(self):
        data = {"imie": "Anna", "email": "anna@example.com", "wiadomosc": "Dzień dobry"}
        self.assertEqual(self.client.post("/kontakt/", data).status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ["anna@example.com"])
        self.client.post("/kontakt/", {**data, "website": "spam"})
        self.assertEqual(len(mail.outbox), 1)

    def test_admin_login_page(self):
        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
