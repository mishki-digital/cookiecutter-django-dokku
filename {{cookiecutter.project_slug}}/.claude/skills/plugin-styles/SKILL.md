---
name: plugin-styles
description: Style milton's CMS plugins (section, row, column, card, hero, slider, slide, collapsible, responsive image) - add a type or theme that editors can choose, change a plugin's look, or give a plugin markup of its own. Use when a design needs a new kind of card, section or hero. General rules for names and SCSS are in scss-styles.
---

# Style milton's plugins

milton's `milton.css` has the structure only (grid, slider mechanics). The look is in
`web/static/styles/components/`. The site's `main.css` is loaded after it, so a rule of
the same specificity wins.

## Which way

| The design needs | Do |
|---|---|
| All cards to look different | Rules for `.card` in `components/_card.scss` |
| Another colour or mood, same markup | A **theme** |
| Another arrangement, same markup | A **type** with milton's template |
| Other or additional markup | A **type** with a template of your own |
| Something with fields of its own | A plugin of your own (`plugin-development`) |

## Add a theme or type

1. Add it in `web/settings/sections/milton.py`. No migration is needed.

   ```python
   MILTON_CARD_THEMES = [
       ("surface-02", _("Dark")),
   ]
   ```

   The form shows a theme field once the list has an entry, and a type field from
   two entries on.

2. Style the class that milton makes of it, `<plugin>-theme-<value>` or
   `<plugin>-type-<value>`, in the plugin's file:

   ```scss
   .card-theme-surface-02 {
     @include mixins.theme-02;
   }
   ```

3. Restart the local server if it does not notice the changed settings.

Pages store the value. Do not rename or remove one that is in use; the label can
change at any time.

## Names

milton's elements are `card-content`, `card-image`, `section-inner` and so on. These
names come from the package, so use them as they are, on one level:
`.card-content { … }`. The markup is in the comment at the top of the component
files and in milton's templates:

```shell
uv run python -c "import milton, pathlib; print(pathlib.Path(milton.__file__).parent / 'templates/milton/plugins')"
```

In a **template of your own** the rules of `scss-styles` apply. Cards, heroes and
slides hold other plugins, so `.card-title` is usually the safer name there.

## A template of your own

1. Copy milton's template to `web/templates/milton/plugins/card_teaser.html`. Use a new
   name: one with the same name replaces milton's for all cards.
2. Keep `{% raw %}{{ attrs }}{% endraw %}` on the root element (classes, id, responsive rules), the
   `include` of `milton/includes/css.html`, and the loop that renders the child
   plugins.
3. Name it as the third value of the type:
   `("teaser", _("Teaser"), "milton/plugins/card_teaser.html")`.
4. After an update of milton, compare the copy with the original.

## Content inside plugins

Editors can put any plugin into a section, column, hero, slide or card. So:

- Do not style names such as `.title` through `.section`, `.row`, `.column` or `.flex`. They
  reach into everything below (`scss-styles`, "Where nested rules reach too far").
- Do not use `>` for text from a text plugin: in edit mode the text editor puts a
  wrapper around it, and the rule would not match there.
- Colours follow the theme only if you use `var(--color-foreground)` and the like.

## Check

Build, lint and test as in `scss-styles`. Then add the plugin to a page with each type
and theme, with and without the optional parts (image, link, date), inside a
narrow column, and look at it **in edit mode and published**.
