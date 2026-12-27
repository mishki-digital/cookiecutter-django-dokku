# {{ cookiecutter.project_name }}

Django-based website with Django CMS.

## Project Structure

```
{{ cookiecutter.project_slug }}                    # Project ROOT
├── web/                    # Django root
│   ├── apps/               # All Django apps
│   │   ├── vite/           # Vite asset management
│   │   └── ...             # Other apps
│   ├── settings/
│   │   └── local.py        # Local development settings
│   ├── static/             # Static assets (SCSS, scripts)
│   ├── templates/          # Django templates
│   └── manage.py
├── docker-compose.yml      # Database containers
├── pyproject.toml          # Python packages (uv); exact versions in uv.lock
└── package.json            # Frontend build tools
```

## CMS Plugins

The layout and content plugins (Section, Row, Column, Hero, Card, Slider,
Responsive image, Collapsible) come from the
[milton](https://github.com/mishki-digital/milton) package, which
`pyproject.toml` installs from its git repository (`[tool.uv.sources]`). It is not an app of
this project.

- Settings: `web/settings/sections/milton.py` (types, themes, breakpoints, image size sets)
- Styles: milton ships structural CSS only. The design is in
  `web/static/styles/components/`. Milton writes the CSS of editors'
  responsive rules into the page itself, scoped to the plugin.
- `web/static/styles/_milton.scss` is generated from `MILTON_BREAKPOINTS` and
  `MILTON_GRID_COLUMNS` (`nim milton_scss robot.nims`, i.e. `manage.py
  milton_scss`): never edit it by hand. Use `@use "milton";` and
  `@include milton.screens("md") { ... }` (or `"md", above` / `"md", only`)
  to style the same screens as the editors' rules; `mixins/_responsive.scss`
  takes its widths from it. CI fails while it is out of date.

Ready-made groups of plugins that editors copy into their pages come from
[plugin-presets](https://github.com/mishki-digital/plugin-presets) (app
`plugin_presets`), installed the same way. Presets are content in the database,
made in the CMS; the library is at `/plugin-presets/`. For previews in another page
layout set `PLUGIN_PRESET_TEMPLATES` (see its README). A plugin with
`child_classes` must list `PresetInsertPlugin` to offer presets inside it.

A plugin of the project's own is an app in `web/apps/`, based on milton's base
classes. Its app must be in `REDAKTOR_PERMISSIONS`, or editors cannot use it. See
the skill `plugin-development`. Every plugin has two documentation entries, one
for content managers (with screenshots of the form and the result) and one for
developers.

## Development Setup

### Database
```bash
# Start PostgreSQL
docker-compose up -d
```

### Python Environment
Python and its packages are managed with uv: `pyproject.toml` lists them,
`uv.lock` pins them. Run `uv sync` after pulling, add packages with
`uv add <name>` (`--group dev|test|docs|prod` for a group), and run every
Python command through `uv run`. Never use pip or edit `uv.lock` by hand.

### Django Commands
Always use local settings:
```bash
cd web
uv run python manage.py <command> --settings=settings.local
```

### Frontend Build
```bash
# Build Aurelia and SCSS assets
npm run build

# Development mode with hot reload
npm run dev
```

Templates load built or dev-server assets with the `vite_asset` tag. Every
Vite frontend (the project's own and any that belongs to a Django app) is
registered in `web/settings/sections/vite.py` with its own dev server port.
See `web/apps/vite/README.md`.

## Documentation

`docs/source/` is the documentation (Sphinx): the editor guide in `content/`,
pages about the project's own plugins for developers in `developer/`. Preview with
`nim docs_live robot.nims` (http://localhost:8001). `conf.py` copies milton's
plugin guide into `docs/source/content/plugins/milton/` on every build: never
edit or commit that folder. Build with `nim build_docs robot.nims`; the
build in `docs/build/` is not committed. `nim deploy_docs robot.nims [env]`
uploads it to the server, where `/admin/docs/` serves it to staff. How to
write it: skill `documentation`.

## Testing

```bash
cd web
uv run pytest
```

pytest.ini is configured to use `settings.local` automatically.

## Code Style

- **Python**: Black
- **JavaScript/TypeScript**: Biome (`npm run check`)
- **SCSS**: Stylelint (`npm run stylelint`). No BEM
  (`__`, `--`): `.teaser .title` or `.teaser-title`. Styles for content text go into
  `components/_text.scss`, which the site and the text editor share. Details in
  the skills `scss-styles`, `wysiwyg-styles` and `plugin-styles`

## Conventions

- Prefer Django class-based views
- All apps reside in `web/apps/`

