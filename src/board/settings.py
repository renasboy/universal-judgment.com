import os
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
DEBUG = os.getenv("UJ_DEV") == "1"
TIME_ZONE = "UTC"
SECRET_KEY = "local-testing-only" if DEBUG else os.environ["SECRET_KEY"]
ORIGIN = os.getenv("PUBLIC_ORIGIN", "http://localhost:8000").rstrip("/")


ALLOWED_HOSTS = [urlparse(ORIGIN).hostname] + (
    ["127.0.0.1", "testserver"] if DEBUG else []
)
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.sessions", "board"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
WHITENOISE_ROOT = ROOT / "site/dist"
ROOT_URLCONF = "board.urls"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_AGE = 86400 * 90
DATA_UPLOAD_MAX_MEMORY_SIZE = 16384
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "judgment"),
        "HOST": os.getenv("PGHOST", "localhost"),
        "USER": os.getenv("POSTGRES_USER", "judgment"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "PORT": os.getenv("PGPORT", "5432"),
    }
}
if DEBUG and os.getenv("SQLITE") == "1":
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ROOT / "demo.sqlite3",
    }
