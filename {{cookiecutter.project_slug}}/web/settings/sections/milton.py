"""
Settings of the milton package (layout and content plugins).

Every setting is optional; what is left out keeps milton's default. Changing
one never needs a migration, and ``manage.py check`` reports malformed values.
Milton renders class names from some of these values
(``section-type-narrow``, ``section-theme-surface-01``); the styles for them
are in ``web/static/styles``. The CSS of the editors' responsive rules is
written into the page by milton itself.
"""

from django.utils.translation import gettext_lazy as _

## BREAKPOINTS
# Named screen widths in px; each name stands for "screens up to this width".
# Editors set responsive rules per breakpoint. The project's SCSS reads them
# from web/static/styles/_milton.scss: after changing them, run
# `nim milton_scss robot.nims` to write that file again (CI checks it).

MILTON_BREAKPOINTS = {
    "sm": 374,
    "md": 640,
    "lg": 1024,
    "xl": 1200,
    "xxl": 1440,
}

## TYPES
# Template variants: (value, label, template). With fewer than two entries
# the plugin form has no type field.

MILTON_SECTION_TYPES = [
    ("default", _("Default"), "milton/plugins/section.html"),
    ("narrow", _("Narrow"), "milton/plugins/section.html"),
    ("full-width", _("Full width"), "milton/plugins/section.html"),
]

MILTON_RESPONSIVE_IMAGE_TYPES = [
    ("default", _("Default"), "milton/plugins/responsive_image.html"),
    ("square", _("Square"), "milton/plugins/responsive_image.html"),
]

MILTON_HERO_TYPES = [
    ("default", _("Default"), "milton/plugins/hero.html"),
]

MILTON_CARD_TYPES = [
    ("default", _("Default"), "milton/plugins/card.html"),
]

## THEMES
# Theme hooks: (value, label). Milton only adds a class such as
# section-theme-<value>; the project styles it. While a list is empty, the
# plugin form has no theme field.

MILTON_SECTION_THEMES = [
    # ("surface-01", _("Surface 01")),
    # ("surface-02", _("Surface 02")),
]

MILTON_ROW_THEMES = []

MILTON_COLUMN_THEMES = []

MILTON_HERO_THEMES = [
    # ("dark", _("Dark")),
]

MILTON_CARD_THEMES = [
    # ("02", _("Color Theme 02")),
]

MILTON_SLIDE_THEMES = []

MILTON_RESPONSIVE_IMAGE_OVERLAY_THEMES = [
    ("dark", _("Dark")),
    ("light", _("Light")),
]

## SLIDER DEFAULTS
# What a slider does where an editor leaves a field empty.

MILTON_SLIDER_DEFAULTS = {
    "autoplay": True,
    "speed": 700,
    "space_between": 30,
    "navigation": True,
    "slides_per_view": "1",
    "centered_slides": True,
    "effect": "slide",
}

## SIZE SETS
# Named image sizes. "width" is the widest the image is shown, in px; give
# "height" or "aspect_ratio" (width / height) to crop. The optional "sizes"
# list says what differs up to "max_width", from "min_width", or between.
# Editors can add more size sets in the admin.

MILTON_SIZE_SETS = {
    "teaser_large": {
        "label": _("Teaser, large"),
        "width": 975,
        "height": 592,
        "sizes": [
            {"max_width": 480, "width": 480, "height": 291},
            {"max_width": 768, "width": 768, "height": 466},
            {"max_width": 1200, "width": 975, "height": 592},
        ],
    },
    "teaser": {
        "label": _("Teaser"),
        "width": 400,
        "aspect_ratio": 1.5,
        "sizes": [
            {"max_width": 480, "width": 320, "aspect_ratio": 0.8},
            {"max_width": 768, "width": 400, "aspect_ratio": 1.5},
        ],
    },
}
