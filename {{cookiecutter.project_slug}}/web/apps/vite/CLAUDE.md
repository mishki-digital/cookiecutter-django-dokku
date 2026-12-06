{% raw %}# Vite Django App - Claude Guide

## Overview

A small Django app that loads the bundles of the project's Vite frontends into
Django templates. Several frontends can exist side by side, each with its own
`vite.config.ts`, dev server port and build manifest. `README.md` in this
folder is the user documentation; read it for the settings keys, the tag
syntax and the steps for adding a frontend.

## Architecture

```
settings/sections/vite.py     VITE_APPS: one entry per frontend
            │                 (dev_url, manifest, entry, entries)
            ▼
apps.py  ViteConfig           reads every manifest at startup
            │                 into ViteConfig.manifests
            ▼
utils.py                      is_vite_dev_running()  DEBUG only, cached 5 s
            │                 get_manifest()         re-read on change in DEBUG
            │                 get_vite_assets()      dev server URLs or built URLs
            │                 get_vite_url()         URL of one bundle's file
            │                 get_vite_media()       the same as forms.Media
            ▼
templatetags/vite_tags.py     {% vite_asset 'app' ['bundle'] [only='css'|'js'] %}
                              {% vite_asset_url 'app' 'bundle' %}
                              {% vite_is_dev 'app' %}
```

## Rules

- A new frontend is registered in `settings/sections/vite.py`, nowhere else.
  Its `dev_url` port has to match `server.port` in its `vite.config.ts` and
  must not be used by another frontend.
- Templates load assets only through `vite_asset`, or `vite_asset_url` where
  the tag needs attributes of its own (the print stylesheet in `base.html`).
  Do not hard-code paths into a build folder: built file names may carry a
  hash. The one exception is `contentsCss` in `settings/sections/templates.py`,
  a setting that cannot ask the manifest; `vite.config.ts` keeps that file
  name fixed.
- The second argument of `vite_asset` is the bundle name (default `main`).
  Use `only='css'` / `only='js'` to split stylesheets and script.
- The dev server is only asked with `DEBUG` on. Tests run without `DEBUG`
  and therefore always resolve from the manifests.
- A bundle other than `main` needs its source path in `entries` to be loaded
  from the dev server. Without it the built file is used.

## Common Tasks

### Adding a frontend

See "Adding a frontend to a Django app" in `README.md`.

### Checking what a tag will load

```python
from vite.utils import get_vite_assets, is_vite_dev_running

get_vite_assets("default")            # [{"type": "css", "url": ...}, {"type": "js", ...}]
get_vite_assets("dashboard", "editor")
is_vite_dev_running("default")
```

### Missing assets

A missing manifest or bundle renders nothing and logs a warning through the
`vite.utils` logger (once per problem). Build the frontend and check the
`manifest` path and the bundle name.

## Tests

`tests.py` covers the lookup in a manifest, the dev server switch per
frontend, the tag options and the project's own `default` frontend, which has
to resolve from the committed build in `web/static/dist`.

## No Models/Migrations

This app has no database models or migrations.
{% endraw %}
