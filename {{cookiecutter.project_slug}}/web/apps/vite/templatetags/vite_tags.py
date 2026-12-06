{% raw %}# vite/templatetags/vite_tags.py
from django import template
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from vite.utils import get_vite_assets, get_vite_url, is_vite_dev_running

register = template.Library()


@register.simple_tag
def vite_asset(app_name, bundle_name="main", only=None):
    """
    Output the script and link tags of one bundle of a Vite frontend.

    ``only="css"`` / ``only="js"`` outputs just the stylesheets or just the
    scripts, so the stylesheets can go into the head and the script to the
    end of the body.

    Usage:
        {% vite_asset 'default' %}
        {% vite_asset 'default' only='css' %}
        {% vite_asset 'dashboard' 'editor' only='js' %}
    """
    if only not in (None, "css", "js"):
        raise template.TemplateSyntaxError(
            f"vite_asset: only must be 'css' or 'js', not {only!r}"
        )

    assets = get_vite_assets(app_name, bundle_name)
    if only:
        assets = [asset for asset in assets if asset["type"] == only]

    tags = []
    for asset in assets:
        if asset["type"] == "css":
            tags.append(format_html('<link rel="stylesheet" href="{}">', asset["url"]))
        else:
            tags.append(
                format_html('<script type="module" src="{}"></script>', asset["url"])
            )

    return format_html_join("\n", "{}", ((tag,) for tag in tags)) or mark_safe("")


@register.simple_tag
def vite_asset_url(app_name, bundle_name="main"):
    """
    The URL of a bundle's file, for a tag that vite_asset cannot write.
    Empty if the bundle is unknown.

    Usage:
        {% vite_asset_url 'default' 'print' as print_css %}
        {% if print_css %}
          <link rel="stylesheet" href="{{ print_css }}" media="print">
        {% endif %}
    """
    return get_vite_url(app_name, bundle_name)


@register.simple_tag
def vite_is_dev(app_name):
    """Whether a frontend is loaded from its dev server right now."""
    return is_vite_dev_running(app_name)
{% endraw %}
