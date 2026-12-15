"""Tests: SQLite in memory, e-mails kept in memory, fast password hashing.
Run: python manage.py test --settings=config.settings.test"""
import os

# base.py reads these from .env; tests must not need the real one
for key, value in {
    "SECRET_KEY": "test-only-secret-key", "ALLOWED_HOSTS": "testserver,localhost,nexuslab.pl,gratka.nexuslab.pl",
    "DB_NAME": "x", "DB_USER": "x", "DB_PASSWORD": "x", "DB_HOST": "localhost", "DB_PORT": "5432",
    "GMAIL_EMAIL": "test@example.com", "GMAIL_APP_PASSWORD": "x",
}.items():
    os.environ.setdefault(key, value)

from .base import *  # noqa: E402,F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
CELERY_TASK_ALWAYS_EAGER = True
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
