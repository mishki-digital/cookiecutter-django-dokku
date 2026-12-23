{% raw %}import os
from django.utils.translation import gettext_lazy as _

TEMPLATES_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "../templates"
)

CMS_PERMISSIONS = True
CMS_TEMPLATES = [
    ("cms/standard_with_title.html", _("Standard (w/Title)")),
    ("cms/standard_no_title.html", _("Standard (no Title)")),
]

DJANGOCMS_PICTURE_NESTING = True


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [TEMPLATES_DIR],
        "APP_DIRS": True,
        "OPTIONS": {
            "debug": True,
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.i18n",
                "sekizai.context_processors.sekizai",
                "cms.context_processors.cms_settings",
                'common.context_processors.debug_mode',  # Add the custom processor
            ],
        },
    },
]

TEXT_EDITOR = "djangocms_text.contrib.text_ckeditor4.ckeditor4"
# TEXT_EDITOR = "djangocms_text_ckeditor5.ckeditor5"


CKEDITOR_SETTINGS = {
    "language": "{{ language }}",
    # Built from web/static/styles/ckeditor.scss. vite.config.ts keeps this
    # file name fixed, so that it can be named here.
    "contentsCss": "/static/dist/ckeditor.css",
    # The text styles an editor can choose. Their CSS is in
    # web/static/styles/components/_text.scss, which the site and the editor
    # share; a test checks that both have every class named here.
    # For example:
    # {"name": "Intro", "element": "p", "attributes": {"class": "intro"}},
    "stylesSet": [],
    "skin": "moono-lisa",
}

TEXT_EDITOR_SETTINGS = CKEDITOR_SETTINGS

FORM_RENDERER = "common.form_renderer.CustomFormRenderer"
{% endraw %}
