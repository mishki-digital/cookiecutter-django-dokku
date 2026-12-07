from .base import *
import os
import re

from django.core.exceptions import ImproperlyConfigured

DEBUG = False

if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY is not set. Create one on the server with "
        "`nim set_secret_key robot.nims`."
    )

ALLOWED_HOSTS = [
    "{{cookiecutter.host_ip}}",
    "{{ cookiecutter.domain }}",
]

CSRF_TRUSTED_ORIGINS = [
    "https://{{ cookiecutter.domain }}",
]

if os.getenv("DATABASE_URL"):
    # Parse the DATABASE_URL env var.
    USER, PASSWORD, HOST, PORT, NAME = re.match(
        "^postgres://(?P<username>.*?)\:(?P<password>.*?)\@(?P<host>.*?)\:(?P<port>\d+)\/(?P<db>.*?)$",
        os.getenv("DATABASE_URL", ""),
    ).groups()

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
    print("#### COULD NOT GET DOKKU ENVIRONMENT CONFIG #####")
    DATABASES = {"default": {}}


STATIC_URL = "/static/"
STATIC_ROOT = "/var/www/static/"
MEDIA_URL = "/media/"
MEDIA_ROOT = "/var/www/media/"
# Uploaded by `nim deploy_docs robot.nims`. A storage mount of its own, not
# below MEDIA_ROOT: nginx serves media to everyone, the docs are staff only.
DOCS_ROOT = "/var/www/docs"

# Logging configuration to filter out Invalid Host header errors
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "skip_disallowed_host": {
            "()": "logging_filters.IgnoreDisallowedHostFilter",
        }
    },
    "handlers": {
        "mail_admins": {
            "level": "ERROR",
            "filters": ["skip_disallowed_host"],
            "class": "django.utils.log.AdminEmailHandler",
        },
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console", "mail_admins"],
            "level": "INFO",
        },
        "django.security.DisallowedHost": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
