import os, sys
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve(strict=True).parent.parent
ROOT_DIR = BASE_DIR.parent

# Load environment variables from .env file
load_dotenv(ROOT_DIR / ".env")

# The secret key comes from the environment and is never part of the code.
# On the server it is a Dokku config value, created by
# `nim create_dokku_app robot.nims`. Local development and tests fall back to
# an insecure key (settings/local.py); settings/prod.py refuses to start
# without a real one.
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")

ADMINS = [
    ("{{ cookiecutter.full_name }}", "{{ cookiecutter.email }}"),
]

# Application definition
SITE_ID = 1
DEFAULT_AUTO_FIELD = "django.db.models.AutoField"

sys.path.insert(0, os.path.join(BASE_DIR, "apps"))

INSTALLED_APPS = [
    "djangocms_admin_style",
    "django.contrib.sites",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "docs",
    "cms",
    "menus",
    "treebeard",
    "parler",
    "sekizai",
    "filer",
    "easy_thumbnails",
    "robots",
    "django_extensions",
    "colorfield",
    "meta",
    # "djangocms_versioning",
    "djangocms_alias",
    "djangocms_text",
    # "djangocms_text_ckeditor5",
    "djangocms_text.contrib.text_ckeditor4",
    "djangocms_link",
    "djangocms_file",
    "djangocms_video",
    "djangocms_googlemap",
    "djangocms_icon",
    "djangocms_attributes_field",
    "milton",
    "plugin_presets",
    # local apps
    "common",
    "vite",
]

MIDDLEWARE = [
    # Answers /health/, before anything looks at the host name
    "common.middleware.HealthCheckMiddleware",
    "cms.middleware.utils.ApphookReloadMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.contrib.sites.middleware.CurrentSiteMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "cms.middleware.user.CurrentUserMiddleware",
    "cms.middleware.page.CurrentPageMiddleware",
    "cms.middleware.toolbar.ToolbarMiddleware",
    "cms.middleware.language.LanguageCookieMiddleware",
]

ROOT_URLCONF = "urls"

WSGI_APPLICATION = "wsgi.application"


# Password validation
# https://docs.djangoproject.com/en/1.11/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

LOCALE_PATHS = (BASE_DIR / "locale",)

STATIC_URL = "/static/"
MEDIA_URL = "/media/"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_ROOT = ROOT_DIR / "local/local_media"
STATIC_ROOT = ROOT_DIR / "local/local_static"
STATICFILES_FINDERS = (
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
)

THUMBNAIL_HIGH_RESOLUTION = True

THUMBNAIL_PROCESSORS = (
    "easy_thumbnails.processors.colorspace",
    "easy_thumbnails.processors.autocrop",
    "filer.thumbnail_processors.scale_and_crop_with_subject_location",
    "easy_thumbnails.processors.filters",
)

META_USE_OG_PROPERTIES = True
META_SITE_PROTOCOL = "https"
META_SITE_DOMAIN = "{{ cookiecutter.domain }}"
META_INCLUDE_KEYWORDS = [
    "keyword",
]
META_DEFAULT_KEYWORDS = [
    "keyword",
]
META_IMAGE_URL = "frontend/assets/images/logo.png"

FILE_UPLOAD_MAX_MEMORY_SIZE = 10000000

X_FRAME_OPTIONS = "SAMEORIGIN"
TEXT_INLINE_EDITING = True

CMS_CONFIRM_VERSION4 = True

from django.utils.translation import gettext_lazy as _

CMS_PLACEHOLDER_CONF = {
    "header_content": {"name": _("Header Content")},
    "additional_content": {"name": _("Additional Content")},
}

# The editor guide (docs/), served at /admin/docs/ to staff only. Built with
# `nim build_docs robot.nims`; the build is not in git.
DOCS_ROOT = os.path.join(ROOT_DIR, "docs/build/html")
DOCS_ACCESS = "staff"

from .sections.languages import *
from .sections.api import *
from .sections.templates import *
from .sections.milton import *
from .sections.permissions import *
from .sections.vite import *

# -- EMAIL -- #
EMAIL_HOST = ""
EMAIL_HOST_USER = ""
EMAIL_HOST_PASSWORD = ""
DEFAULT_FROM_EMAIL = ""
SERVER_EMAIL = ""
EMAIL_PORT = 587
# Port 587 (submission) needs STARTTLS before the server accepts a login.
EMAIL_USE_TLS = True

# -- LOGGING -- #
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "WARNING",
    },
    "loggers": {
        "django.security.DisallowedHost": {
            "handlers": ["console"],
            "propagate": False,
        },
    },
}

SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# Django's default "same-origin" sends no Referer to other sites. YouTube and
# Vimeo players check the embedding site by its referrer and fail without it
# ("Video player configuration error"). This policy sends the bare origin.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"