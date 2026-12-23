---
name: scss-styles
description: Write or change SCSS for this site - naming of classes, where a style belongs, new components, variables, colour themes, fonts, spacing and breakpoints. Use for any work on the look or layout of the site, new templates with their own markup, or a review of styles. Also use wysiwyg-styles for text that editors write, and plugin-styles for milton's plugins.
---

# Write styles

## Names

**No BEM:** no `card__title`, no `card--large`. Stylelint rejects both. There are
two ways to name an element inside a component, and both are fine:

| | Use it when |
|---|---|
| `.teaser .title` | The component is complete in itself, and shares the look of `.title` with others |
| `.teaser-title` | The component can hold other components or plugins, or the element has nothing in common with other titles |

Prefer the first where both work. Use one of them for all elements of a
component, and write the second without the parent: `.teaser-title`, not
`.teaser .teaser-title`.

```html
<article class="teaser">
  <h2 class="title">…</h2>
  <p class="text">…</p>
</article>
```

- One plain noun per element: `title`, `text`, `image`, `date`, `actions`, `inner`.
- A variant is a second class: `.teaser.highlighted`. Never style `.large` or
  `.active` on its own.
- States come from the markup where possible: `[open]`, `[aria-expanded="true"]`,
  `:disabled`.

## General and nested rules

With simple names, one element can be styled in two places, and each decides
something else:

| | Decides |
|---|---|
| `.title` | What titles have in common: font, weight, line height |
| `.teaser .title` | What is special here: margin, padding, alignment, and limits such as `max-width` or a number of lines |

```scss
.teaser {
  display: grid;
  gap: var(--gap);
  padding: var(--spacing);

  .title {
    margin: 0;
    max-width: 20em;
  }
}
```

The template has no general `.title` yet. Add one in a file of its own,
`components/_title.scss`, once two components share the look. It is not a style
for the text editor, so it does not go into `_text.scss`.

Before adding a general rule, search for the class (`git grep "\btitle\b" web`). It
applies to every element with that name on the whole site.

## Where nested rules reach too far

`.teaser .title` also matches the title of anything **inside** the teaser. On a
CMS page, editors nest plugins freely. And with `.section .title` and
`.teaser .title` on the same element, not the closer parent wins but the rule
that comes later in the CSS. So:

1. **Only style names inside components that are complete in themselves**, such as a
   teaser, card or slide. **Never** inside containers that hold any content:
   `section`, `row`, `column`, `flex`, `.hero-content`, `.collapsible-content`, `main`.
   Give those spacing through `gap` and padding, and use names such as
   `.hero-title` for elements of their own.
2. **Use `>` where one component contains another and the markup is in your own
   template**: `.teaser > .title`. Not for content from plugins: in edit mode the
   CMS puts an extra element around text, so `>` would match on the live page but
   not for the editor.
3. Two levels are enough. `.teaser .header .title` is a sign of a component of its
   own.
4. No ids and no `!important`. They break the order of general and nested rules.
   (`print.scss` is the exception.)

## Names that are taken

milton uses these on its plugins: `card`, `collapsible`, `column`, `flex`, `hero`,
`image`, `responsive-image`, `row`, `section`, `slide`, `slider`. Do not name a component
of your own like that: milton's CSS would apply to it. `cms-*`, `cke_*` and
`swiper*` belong to the CMS, the text editor and the slider.

milton's own elements have prefixed names such as `card-content` and
`section-inner`. They come from the package: use them as they are, and do not
take them as a model. See `plugin-styles`.

## The foundation (`web/static/styles/`)

| Path | What |
|---|---|
| `variables/` | Custom properties: colours, fonts, spacing. Change the design here first |
| `mixins/` | Fonts, colour themes, layout, breakpoints |
| `components/` | One file per component, loaded in `main.scss` |
| `components/_text.scss` | Styles of content text, shared with the text editor (`wysiwyg-styles`) |
| `_milton.scss` | Generated: never edit it (`nim milton_scss robot.nims`) |
| `ckeditor.scss`, `print.scss` | The text editor, and printing |

- **Values** come from variables: `var(--spacing)`, `--spacing-slim`, `--spacing-large`,
  `--gap`, `--border`, `--border-radius`. A misspelt
  one gives no error in the build, the rule just does nothing; the tests find it.
- **Colours:** use `var(--color-foreground)`, `--color-background` and
  `--color-highlight`, not the numbered ones. A theme (`@include mixins.theme-02`)
  sets them for everything inside, so a component fits on every background.
- **Fonts:** `mixins.font-…`. They only refer to variables. A new size is a new
  variable plus a mixin.
- **Breakpoints:** for the same screens as the editors' responsive rules:

  ```scss
  @use "../milton";

  .teaser {
    @include milton.screens("md") { grid-template-columns: 1fr; }          // md and narrower
    @include milton.screens("lg", above) { padding: var(--spacing-large); }
  }
  ```

  The older `mixins.small(down)`, `mixins.medium(up)` and so on use the same widths. Do
  not mix both in one file, and do not write widths in pixels.

## A new component

1. Look whether a milton plugin with a type or theme does the job
   (`plugin-styles`).
2. Create `components/_teaser.scss`, start it with `@use "../mixins";` if needed,
   and add it to `main.scss` and `components/index.scss`.
3. Write the markup it is for as a comment at the top if it is not obvious.
4. `npm run dev` shows changes live.

## Before committing

```shell
npm run stylelint
npm run build
cd web && uv run pytest apps/vite
```

Commit `web/static/dist/` as well: the server does not build it. Look at the page
narrow and wide, on each colour theme it can be used on, with a long title, and
**in the CMS edit mode**.

The tests fail if a stylesheet uses a variable that has no value.
