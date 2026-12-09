"""Izolowane środowisko Selenium: SQLite, bez Gemini i danych użytkownika."""
import os

os.environ.setdefault("DJANGO_SECRET_KEY", "selenium-local-test-key-only")

from config.settings import *  # noqa: E402,F403

DATABASES = {
    "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
}
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]
DEBUG = True
GEMINI_API_KEY = ""
