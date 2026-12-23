---
name: plugin-development
description: Build or change a django CMS plugin of this project's own - app, model, form, template, migration, permissions, nested plugins, caching and tests. Use when editors need content with its own fields that no installed plugin offers, or when an existing own plugin gets new fields or misbehaves. For a new look of milton's plugins use plugin-styles instead.
---
{% raw %}
# Develop a plugin

## Is a plugin needed?

Every plugin costs migrations, tests, documentation and care on each CMS update.
Check first, in this order:

1. Can editors build it from existing plugins? Then it may only need a chapter in
   the guide (`documentation`).
2. Is it a card, hero or section with another look or markup? That is a type or
   theme (`plugin-styles`).
3. Does the content appear in several places, or need a list, a filter or a page of
   its own (news, events, team)? That is a **normal model with an admin**, and the
   plugin only selects or lists it. Never store such data in plugins: it cannot be
   queried or reused well.
4. Otherwise: a plugin, as below.

Agree on the fields with the user before writing the model. Few, clear fields are
better than many options; each option needs CSS and a test.

## Files

One app per topic in `web/apps/`, here `quotes`:

```
web/apps/quotes/
├── __init__.py
├── migrations/__init__.py
├── models.py
├── cms_plugins.py
├── templates/quotes/quote.html
└── tests.py
```

Add `"quotes"` to the local apps in `INSTALLED_APPS` (`web/settings/base.py`). The CMS finds
`cms_plugins.py` by its name.

`models.py`:

```python
from django.db import models
from django.utils.translation import gettext_lazy as _
from milton.fields import SizeSetField
from milton.models.base import MiltonPlugin
from milton.models.mixins import ImageMixin


class Quote(ImageMixin, MiltonPlugin):
    text = models.TextField(_("Quote"))
    name = models.CharField(_("Name"), max_length=200, blank=True, default="")
    size_set = SizeSetField()

    def get_short_description(self):
        """What the structure board shows next to the plugin's name."""
        return self.label or self.name
```

`cms_plugins.py`:

```python
from cms.plugin_pool import plugin_pool
from django.utils.translation import gettext_lazy as _
from milton.cms_plugins.base import ATTRIBUTES_FIELDSET, MiltonPluginBase

from .models import Quote


@plugin_pool.register_plugin
class QuotePlugin(MiltonPluginBase):
    model = Quote
    name = _("Quote")
    module = _("Content")
    render_template = "quotes/quote.html"
    block_class = "quote"

    fieldsets = [
        (None, {"fields": ("label", "text", "name")}),
        (_("Image"), {"fields": ("image", "alt_text", "size_set")}),
        ATTRIBUTES_FIELDSET,
    ]
```

`templates/quotes/quote.html`:

```django
{% load milton %}
<figure{{ attrs }}>
  {% if instance.image %}{% milton_image instance.image instance.size_set alt=instance.get_alt_text css_class="quote-image" %}{% endif %}
  <blockquote>{{ instance.text|linebreaks }}</blockquote>
  {% if instance.name %}<figcaption>{{ instance.name }}</figcaption>{% endif %}
</figure>
```

milton's base classes give the plugin a label, extra attributes, themes and responsive
rules like all others. `{{ attrs }}` on the root element carries all of these, so keep it.
Themes, responsive fields and more mixins (link, caption) are described under
"Extending milton" in [milton's documentation](https://github.com/mishki-digital/milton/blob/main/docs/source/developer/extending.rst).

Then create the migration, look at it, and commit it with the code:

```shell
uv run python web/manage.py makemigrations quotes --settings=settings.local
uv run python web/manage.py migrate --settings=settings.local
```

## Permissions: easy to forget

A superuser sees every plugin, an editor only those of allowed apps. Add the app to
`REDAKTOR_PERMISSIONS` in `web/settings/sections/permissions.py`:

```python
    "quotes": "__all__",
```

`migrate` gives the group the permissions, on the server with the next deploy. List
single models instead of `"__all__"` if the app has models that editors must not change.

## Plugins inside plugins

| Setting on the plugin class | Effect |
|---|---|
| `allow_children = True` | Other plugins can be put inside |
| `child_classes = ["QuotePlugin"]` | Only these |
| `require_parent = True`, `parent_classes = [...]` | Can only be added inside these |

Render the children in the template:

```django
{% load cms_tags %}
{% for plugin in instance.child_plugin_instances %}{% render_plugin plugin %}{% endfor %}
```

For repeated items prefer child plugins to a formset (`inlines`): editors can sort, copy
and extend them.

## Traps

- **Copying loses relations.** The CMS copies a plugin's own fields when a page or
  language is copied. Many-to-many fields and models that point to the plugin
  must be copied in `copy_relations(self, old_instance)` on the model.
- **Rendered content is cached.** A plugin that lists other data can be out of date
  for a while. One that depends on the visitor (forms with a CSRF token, login state,
  random choice) needs `cache = False` on the plugin class. Otherwise one visitor's
  version is shown to all.
- **`|safe` on text from editors** lets scripts into the page. Leave the escaping on. For
  formatted text put a text plugin inside instead of building an editor field.
- **Overriding `render()`:** call `super().render(context, instance, placeholder)` first, or
  `attrs` is missing. Do not run queries in the template.
- **Renaming the plugin class or removing the app** breaks every page that uses it: the class
  name is stored in the database (`CMSPlugin.plugin_type`). To rename, update that
  column in a data migration. To remove a plugin, delete its instances first.
- **New fields** need a default, or `blank=True`, for the plugins that already exist.
- **JavaScript** must also run after an edit in the CMS, which replaces the markup without
  loading the page. `base.html` sends the event `cms-content-refresh` on `document` for this.

## Styles

`web/static/styles/components/_quote.scss`, see `scss-styles`. A plugin that holds other
plugins should name its elements `.quote-image`, not `.quote .image`.

## Documentation: always two entries

**Every new plugin gets both, in the same commit as the code.** Templates for them are in
the skill `documentation`.

1. **Content managers**, `docs/source/content/plugins/<name>.rst`: a description, when and how to
   use it step by step, every field, and two screenshots: the **editing form** and the
   **result on the site**.
2. **Developers**, `docs/source/developer/plugins/<name>.rst`: purpose, how it works, settings, what to
   watch out for.

A changed field or look means updating the entries and the screenshots too.

## Tests

`tests.py`, with the least that finds the usual mistakes: it renders, its form opens, and
editors may use it.

```python
import pytest
from cms.api import add_plugin, create_page
from cms.models import PageContent
from django.urls import reverse


@pytest.fixture
def page(admin_user):
    return create_page(
        "Quotes", "cms/standard_no_title.html", "en", created_by=admin_user
    )


@pytest.fixture
def placeholder(page):
    content = PageContent.admin_manager.get(page=page, language="en")
    return content.get_placeholders().get(slot="content")


def test_quote_renders_and_escapes(client, page, placeholder):
    add_plugin(placeholder, "QuotePlugin", "en", text="1 < 2", name="Ada")

    html = client.get(page.get_absolute_url("en")).content.decode()

    assert 'class="quote"' in html
    assert "1 &lt; 2" in html
    assert "<figcaption>Ada</figcaption>" in html


def test_editor_can_open_the_form(client, redaktor_user, placeholder):
    client.force_login(redaktor_user)

    response = client.get(
        reverse("admin:cms_placeholder_add_plugin"),
        {
            "placeholder_id": placeholder.pk,
            "plugin_type": "QuotePlugin",
            "plugin_language": "en",
            "plugin_position": 1,
            "cms_path": "/en/",
        },
    )

    assert response.status_code == 200
    assert 'name="text"' in response.content.decode()
```

```shell
cd web && uv run pytest apps/quotes
```

## Done when

- [ ] The tests pass, and `makemigrations --check` finds nothing to do.
- [ ] Tried in the browser **as an editor, not as a superuser**: add, edit, move, copy, delete.
- [ ] Looks right with only the required fields, with very long text, on a phone, and in
      edit mode.
- [ ] Labels and help texts are clear to someone who does not know the code. Where the
      admin is used in German, they are translated in `web/locale/`.
- [ ] The entry for content managers exists, with screenshots of the form and of the
      result on the site.
- [ ] The entry for developers exists.
- [ ] Both are in their lists, and the strict docs build passes (`documentation`).
{% endraw %}
