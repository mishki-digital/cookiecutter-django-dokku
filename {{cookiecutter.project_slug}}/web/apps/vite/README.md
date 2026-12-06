{% raw %}# Django Vite Integration

A small Django app that loads the bundles of one or more Vite frontends into
Django templates. Each frontend has its own `vite.config.ts`, its own dev
server port and its own build manifest, and all of them are registered in one
settings file.

- **Dev server running** (and `DEBUG` on): the bundle is loaded from that
  frontend's dev server, with hot module reloading.
- **Otherwise** (production, tests, dev server stopped): the built files are
  loaded, looked up in the frontend's Vite manifest.

The decision is made per frontend, so one frontend can run on its dev server
while the others are served from their builds.

## Registering frontends

Frontends are registered in `web/settings/sections/vite.py`:

```python
VITE_APPS = {
    # The project's own styles and scripts (vite.config.ts in the project root)
    "default": {
        "dev_url": "http://localhost:9000",
        "manifest": "dist/.vite/manifest.json",
        "entry": "index.js",
        "entries": {
            "print": "styles/print.scss",
            "ckeditor": "styles/ckeditor.scss",
        },
    },
    # A frontend that belongs to a Django app
    "dashboard": {
        "dev_url": "http://localhost:9100",
        "manifest": "dashboard/webapp/.vite/manifest.json",
        "entry": "src/main.ts",
        "entries": {
            "main": "src/main.ts",
            "editor": "src/editor.ts",
        },
    },
}
```

| Key | Description |
|-----|-------------|
| `dev_url` | Where the frontend's dev server listens. Every frontend needs its own port. Only used with `DEBUG` on. |
| `manifest` | The manifest the build writes, as a static file path (what `{% static %}` would take). The built files are expected next to its `.vite` folder. |
| `entry` | Source path of the `main` bundle, relative to the Vite root. |
| `entries` | Optional. Further bundles of the frontend: name → source path. |

A bundle is one entry point of a frontend (one key of `rollupOptions.input`).
Its name is the key used there.

## Template tags

```django
{% load vite_tags %}

<head>
    {% vite_asset 'default' only='css' %}
</head>
<body>
    <!-- content -->
    {% vite_asset 'default' only='js' %}
</body>
```

| Tag | Output |
|-----|--------|
| `{% vite_asset 'app' %}` | Stylesheets and script of the `main` bundle |
| `{% vite_asset 'app' 'editor' %}` | Stylesheets and script of the `editor` bundle |
| `{% vite_asset 'app' only='css' %}` | Only the `<link rel="stylesheet">` tags |
| `{% vite_asset 'app' only='js' %}` | Only the `<script type="module">` tags |
| `{% vite_asset_url 'app' 'print' %}` | Only the URL of the bundle's file, empty if the bundle is unknown |
| `{% vite_is_dev 'app' %}` | `True` while the frontend is loaded from its dev server |

On the dev server the styles are injected by the script, so `only='css'`
outputs nothing there and the page is styled as soon as the script has run.

A bundle that is missing renders nothing and logs a warning once
(`vite.utils` logger).

`vite_asset_url` is for a tag that `vite_asset` cannot write, such as the
print stylesheet in `base.html`, which needs a `media` attribute:

```django
{% vite_asset_url 'default' 'print' as print_css %}
{% if print_css %}<link rel="stylesheet" href="{{ print_css }}" media="print">{% endif %}
```

On the dev server this links the stylesheet's source, which the dev server
answers with the compiled CSS. Such a link is not hot-reloaded: reload the
page to see a change.

### In Python

`get_vite_media()` returns the same assets as a `forms.Media` object, for
admin forms, CMS toolbars and plugins:

```python
from vite.utils import get_vite_media

class MyToolbar(CMSToolbar):
    @property
    def media(self):
        return get_vite_media("dashboard")          # the main bundle

class MyAdminForm(forms.ModelForm):
    @property
    def media(self):
        return super().media + get_vite_media("dashboard", "editor")
```

## Adding a frontend to a Django app

```
web/apps/dashboard/
├── webapp/                     # Vite root of this frontend
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       └── main.ts
└── static/
    └── dashboard/
        └── webapp/             # build output
            ├── main-[hash].js
            └── .vite/
                └── manifest.json
```

1. Give the frontend a port that no other frontend uses, and let the build
   write a manifest into the app's static folder:

   ```typescript
   // web/apps/dashboard/webapp/vite.config.ts
   import {defineConfig} from 'vite';

   export default defineConfig(({command}) => ({
       // Django serves the built files below /static/, the dev server from /
       base: command === 'build' ? '/static/dashboard/webapp/' : '/',
       server: {
           port: 9100,
           strictPort: true, // fail instead of moving to another port
       },
       build: {
           outDir: '../static/dashboard/webapp',
           emptyOutDir: true,
           manifest: true,
           rollupOptions: {
               input: {
                   main: 'src/main.ts',
               },
           },
       },
   }));
   ```

2. Register it in `web/settings/sections/vite.py` under a key of your choice,
   with the same port and the manifest path below `static/`.

3. Load it in a template: `{% vite_asset 'dashboard' %}`.

Run the frontend's dev server (`npx vite` in its folder) to work on it, and
its build (`npx vite build`) before a deployment. The Django app has to be in
`INSTALLED_APPS`, otherwise its `static` folder is not searched.

## How it works

1. At startup `ViteConfig.ready()` reads the manifest of every registered
   frontend.
2. For each tag, `get_vite_assets()` looks up the frontend and the bundle.
3. With `DEBUG` on it asks the frontend's dev server with a `HEAD` request
   (0.1 s timeout). The answer is cached for 5 seconds per frontend. If the
   server answers, the tag points at `<dev_url>/@vite/client` and
   `<dev_url>/<source path>`.
4. Otherwise the bundle is looked up in the manifest, by its source path or
   by its name. The tag points at the built file and at the CSS files of the
   bundle and of the chunks it imports. The URLs are built with Django's
   `static()`.
5. With `DEBUG` on, a manifest is read again when its file changed, so a
   rebuild shows up without restarting Django.

Without `DEBUG` no dev server is ever asked.

## Troubleshooting

**Nothing is loaded.** Look for a `vite.utils` warning in the Django log. Either
the manifest was not found (build the frontend; check the `manifest` path and
that the app is in `INSTALLED_APPS`) or the bundle name is not in the manifest.

**The dev server runs, but the built files are loaded.** `DEBUG` has to be on,
and `dev_url` has to be the address the dev server prints. If the port was
taken, Vite moves to the next free one unless `strictPort` is set.

**A named bundle is loaded from the build although the dev server runs.** The
dev server needs the bundle's source path: add it to `entries`.

## Requirements

- `requests` (for asking the dev server)
- Vite 5 or newer (manifest in `.vite/manifest.json`)
{% endraw %}
