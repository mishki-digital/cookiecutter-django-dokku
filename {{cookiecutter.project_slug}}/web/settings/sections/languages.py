# Internationalization
# https://docs.djangoproject.com/en/1.11/topics/i18n/

LANGUAGE_CODE = "en"

TIME_ZONE = "Europe/Berlin"

USE_I18N = True

USE_L10N = True

USE_TZ = False

LANGUAGES = [
    ("en", "English"),
    ("de", "German"),
    # ('fr', 'French'),
    # ('it', 'Italian'),
]

USE_THOUSAND_SEPARATOR = True

PARLER_LANGUAGES = {
    1: (
        {
            "code": "de",
        },
        {
            "code": "en",
        },
    ),
    "default": {
        "fallbacks": [
            "de",
            "en",
        ],  # defaults to PARLER_DEFAULT_LANGUAGE_CODE
        "hide_untranslated": False,  # the default; let .active_translations() return fallbacks too.
    },
}
