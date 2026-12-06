# {{ cookiecutter.project_name }}

Django-based website with Django CMS.

## Project Structure

```
{{ cookiecutter.project_slug }}                    # Project ROOT
├── web/                    # Django root
│   ├── apps/               # All Django apps
│   │   ├── milton/         # Contains CMS Plugins and utilities
│   │   ├── vite/           # Vite asset management
│   │   └── ...             # Other apps
│   ├── settings/
│   │   └── local.py        # Local development settings
│   ├── static/             # Static assets (SCSS, scripts)
│   ├── templates/          # Django templates
│   └── manage.py
├── docker-compose.yml      # Database containers
└── package.json            # Frontend build tools
```

## CMS Plugins

The layout and content plugins (Section, Row, Column, Hero, Card, Slider,
Responsive image, Collapsible) come from the
[milton](https://github.com/mishki-digital/milton) package, which
`requirements/base.txt` installs from its git repository. It is not an app of
this project.

- Settings: `web/settings/sections/milton.py` (types, themes, breakpoints, image size sets)
- Styles: milton ships structural CSS only. The design is in
  `web/static/styles/components/`, and the media queries for editors'
  responsive rules are in `_responsive-rules.scss`; keep its breakpoints in
  step with `MILTON_BREAKPOINTS`.

## Development Setup

### Database
```bash
# Start PostgreSQL
docker-compose up -d
```

### Django Commands
Always use local settings:
```bash
cd web
python manage.py <command> --settings=settings.local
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

## Testing

```bash
cd web
pytest
```

pytest.ini is configured to use `settings.local` automatically.

## Code Style

- **Python**: Black
- **JavaScript/TypeScript**: Biome (`npm run check`)
- **SCSS**: Stylelint (`npm run stylelint`)

## Conventions

- Prefer Django class-based views
- All apps reside in `web/apps/`

