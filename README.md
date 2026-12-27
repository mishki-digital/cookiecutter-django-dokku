Django Dokku Cookiecutter Template
==================================

A generated project runs on **Python 3.13** and **PostgreSQL 18**, the same
major version locally (`docker-compose.yml`) and on the Dokku server
(`nim create_and_link_database`). Its Python packages are managed with
[uv](https://docs.astral.sh/uv/): `pyproject.toml` lists them, and `uv.lock`,
written when the project is generated, pins their exact versions.

It installs these Python packages (`dependencies` in `pyproject.toml`):

| Package | Version | What it does |
|---|---|---|
| [Django](https://www.djangoproject.com/) | 5.2.x (LTS) | Web framework |
| [django CMS](https://www.django-cms.org/) | 5.1.x | Content management: pages, placeholders, toolbar |
| [milton](https://github.com/mishki-digital/milton) | 0.3.x | Layout and content plugins: section, row, column, hero, card, slider, responsive image, collapsible |
| [plugin-presets](https://github.com/mishki-digital/plugin-presets) | 0.1.x | Ready-made groups of plugins that editors copy into their pages |
| djangocms-text | 1.1.x | Rich text plugin, set up with CKEditor 4 |
| djangocms-link, -file, -video, -audio, -googlemap, -icon | latest minor | Standard django CMS content plugins |
| djangocms-alias | 3.2.x | Content that is reused on several pages |
| djangocms-versioning | 2.8.x | Draft and published versions (installed, not enabled) |
| djangocms-admin-style | 3.3.x | django CMS look for the Django admin |
| django-filer | 3.6.x | Media library for images and files |
| django-meta | 2.5.x | Meta and Open Graph tags |
| django-robots | 7.0.x | `robots.txt` managed in the admin |
| django-docs | 0.3.x | Serves the built project documentation |
| django-extensions, django-model-utils, django-colorfield | | Helpers: management commands, model mixins, a colour field |
| python-dotenv, requests | | Settings from `.env`; HTTP for the Vite dev server check |
| psycopg2-binary | 2.9.x | PostgreSQL driver |

Further packages, in dependency groups:

| Group | Packages | Installed by |
|---|---|---|
| `dev` | django-debug-toolbar 8, black | `uv sync` |
| `test` | pytest 9, pytest-django, factory-boy, django-coverage-plugin | `uv sync`, CI |
| `docs` | Sphinx 9 with the PyData theme, Mermaid diagrams and sphinx-intl, for the editor guide in `docs/` | `nim build_docs`, `uv sync --group docs` |
| `prod` | gunicorn | the Docker image |


Requirements
------------
Install [uv](https://docs.astral.sh/uv/). It runs cookiecutter without
installing it, and the new project needs it to lock its packages.

Recommended: [nim](https://nim-lang.org/install.html). With it installed,
managing the deployment is much easier. The new project has a file `robot.nims`
with tasks for the Dokku server, so that a single command does the work of many:

| Command | What it does |
|---|---|
| `nim create_dokku_app robot.nims` | One of the tasks that set up the app on a new server |
| `nim deploy robot.nims` | Deploy, with a check of the server's memory and disk |
| `nim status robot.nims` | Show how the server and the app are doing |
| `nim create_backup robot.nims` | Download a backup of the database |
| `nim transfer robot.nims dev live` | Copy the content from one server to another |

`nim help robot.nims` lists all tasks. The project works without nim too; the same
steps then have to be done by hand. How to install nim is described in the new
project's README and documentation (`docs/source/developer/nim.rst`).

Usage
-----
Generate a new project:

```shell
uvx --with jinja2-time cookiecutter gh:mishki-digital/cookiecutter-django-dokku
```

The new project's README explains the setup (`uv sync`, nim, the database, npm).


License
-------
This project is licensed under the terms of the [MIT License](/LICENSE)
