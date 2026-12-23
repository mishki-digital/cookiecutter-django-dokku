---
name: wysiwyg-styles
description: Add or change styles for text that editors write in the CMS text editor (CKEditor, WYSIWYG) - headings, paragraphs, lists, links, tables, quotes, and the entries of its styles menu - so that they look the same in the editor and on the site. Use for every style that affects content text, and when the editor shows text differently from the page.
---

# Styles for the text editor

A style for content text has to exist in **both** stylesheets, `main.css` and
`ckeditor.css`. Do not copy it: put it into `components/_text.scss` (or
`_fonts.scss` for `h1` to `h6`), which both load. Copies drift apart.

## What belongs there

- Text elements: `p`, `ul`, `ol`, `li`, `blockquote`, `table`, `strong`, `a` in text.
- Classes an editor can give to text, such as `.intro`.

Not: components, layout, forms, navigation. **Titles of components** (`.teaser .title`,
`.teaser-title`) are not text styles either. They have limits of their own, and an
editor does not choose them in the text editor.

If a plain element such as `ul` is also used in the navigation, check that the
rule does not change it.

## What the editor cannot show

The editor in the dialog is a page of its own, with only the text in its `body`. The
component around it is missing. So a text style must work without a parent, and
the colours of a theme do not show: text that is white on a dark section is dark
on white in the editor. Do not set fixed colours in text styles; use
`var(--color-…)`.

Inline editing, directly on the page, uses `main.css` and shows everything.

## Add a style an editor can choose

1. **CSS** in `components/_text.scss`, with a general rule that needs no parent:

   ```scss
   .intro {
     font-size: var(--font-size-h4);
     line-height: 1.4;
     max-width: 40em;
   }
   ```

2. **Entry** in `stylesSet` in `web/settings/sections/templates.py`:

   ```python
   {
       "name": "Intro",
       "element": "p",
       "attributes": {"class": "intro"},
   },
   ```

   `element` is what the style can be applied to: `p`, `h2`, or `span` for a part of
   a line. For several elements add one entry each.

3. Build and test. The test fails if a class in `stylesSet` is missing in one of
   the two stylesheets, or if a variable has no value:

   ```shell
   npm run build
   cd web && uv run pytest apps/vite
   ```

4. Open a text plugin, choose the style, save, and compare with the page. The
   browser keeps the editor's stylesheet for long, so reload without cache.

The template comes without styles in this menu. Add only what editors of this site
need, with names that say what a style is for ("Intro", not "Text 24 light").
Nothing that fits only one place, such as the large line of a hero: that is the
component's job. Headings are `h2` and `h3`, not a paragraph that looks like one.

## Renaming or removing a style

The class is stored in the text of every page. Without its CSS, old texts lose
their look silently, so keep the rule until the texts are changed. To see which
texts use it, open a shell with `dokku run {{ cookiecutter.project_slug }} python manage.py shell` on the server:

```python
from djangocms_text.models import Text
Text.objects.filter(body__contains="intro").count()
```

Old versions of a page count as well.
