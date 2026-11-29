from django.conf.global_settings import EMAIL_BACKEND, DEFAULT_FROM_EMAIL

from ..base import *  # noqa: F403,F401


DEBUG = True
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    },
}

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "noreply@blog.local"