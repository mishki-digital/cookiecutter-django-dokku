from .base import *
import os
import re

DEBUG = True

# Only for local development and tests. A server takes its key from the
# DJANGO_SECRET_KEY environment variable (see settings/base.py).
SECRET_KEY = SECRET_KEY or "django-insecure-local-development-only"

ALLOWED_HOSTS = [
    "0.0.0.0",
    "localhost",
    "127.0.0.1",
    "*",
]

CSRF_TRUSTED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:8000",
    "http://localhost:9000",
    "http://127.0.0.1:8000",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:9000",
]

INSTALLED_APPS += [
    "debug_toolbar",
]

# The debug toolbar only shows for requests from these addresses.
INTERNAL_IPS = [
    "127.0.0.1",
]

MIDDLEWARE += [
    "debug_toolbar.middleware.DebugToolbarMiddleware",
]

database_url = os.getenv("DATABASE_URL")
if database_url:
    # Parse the DATABASE_URL env var.
    match = re.match(
        r"^postgres://(?P<username>.*?):(?P<password>.*?)@(?P<host>.*?):(?P<port>\d+)/(?P<db>.*?)$",
        database_url,
    )
    if match:
        USER, PASSWORD, HOST, PORT, NAME = match.groups()
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql_psycopg2",
                "NAME": NAME,
                "USER": USER,
                "PASSWORD": PASSWORD,
                "HOST": HOST,
                "PORT": int(PORT),
                "OPTIONS": {"sslmode": "disable"},
            }
        }
    else:
        print(
            "WARNING: DATABASE_URL is set but doesn't match the expected format. Using default test database configuration."
        )

else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql_psycopg2",
            "NAME": "{{ cookiecutter.project_slug }}_db",
            "USER": "postgres",
            "PASSWORD": "postgres",
            "HOST": "localhost",
            "PORT": 5432,
            "OPTIONS": {"sslmode": "disable"},
        }
    }
