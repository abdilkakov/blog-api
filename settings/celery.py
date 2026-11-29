import os
from pathlib import Path

from celery import Celery
from decouple import Config, RepositoryEnv

ENV_FILE = Path(__file__).resolve().parent / ".env"

if not ENV_FILE.is_file():
    raise RuntimeError("Copy settings/.env.example to settings/.env first.")

environment = Config(RepositoryEnv(str(ENV_FILE)))("BLOG_ENV_ID")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", f"settings.env.{environment}")
app = Celery("settings")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
