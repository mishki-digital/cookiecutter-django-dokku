# {{cookiecutter.project_slug}}

## Getting started

### Setup the Python Environment

Python and its packages are managed with [uv](https://docs.astral.sh/uv/).
Install it once:

```shell
# macOS and Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, in the project folder, create the environment:

```shell
uv sync
```

`uv sync` installs Python 3.13 if it is missing (`.python-version`), creates
`.venv` and installs the packages locked in `uv.lock`, including the `dev`
and `test` groups. Run it again after pulling changes.

In PyCharm open Settings -> Python -> Interpreter, click `Add Interpreter`,
`Add Local Interpreter`, and select the existing `.venv` (or choose the uv
type, which finds it).

Run Python commands through uv, so they use the project's environment:

```shell
uv run python web/manage.py <command> --settings=settings.local
```

### Python packages

The packages are listed in `pyproject.toml`, their exact versions in
`uv.lock`. Commit both.

| Task | Command |
|---|---|
| Add a package | `uv add django-taggit` |
| Add a package to a group | `uv add --group dev ipython` |
| Remove a package | `uv remove django-taggit` |
| Update one package within its allowed range | `uv lock --upgrade-package django-cms` |
| Update all packages within their allowed ranges | `uv lock --upgrade` |
| Show the installed packages as a tree | `uv tree` |
| Show packages with newer versions | `uv tree --outdated --depth 1` |
| Install the docs group as well | `uv sync --group docs` |

After a `uv lock` run `uv sync` to install the new versions. To move to a
new major version (or a new tag of milton or plugin-presets), change its entry in
`pyproject.toml` and run `uv lock`.

| Group | Packages | Installed by |
|---|---|---|
| (main) | Django, django CMS, milton, plugin-presets, plugins, ... | everywhere |
| `dev` | django-debug-toolbar, black | `uv sync` |
| `test` | pytest, pytest-django, factory-boy, django-coverage-plugin | `uv sync`, CI |
| `docs` | Sphinx and its theme and extensions | `uv sync --group docs` |
| `prod` | gunicorn | the Docker image on the server |

### Install nim

The commands for the server, such as `nim deploy robot.nims`, are run with
[nim](https://nim-lang.org/). It is not required, but it makes the deployment
much easier: each task replaces several `ssh`, `dokku` and `git` commands.

```shell
# Windows
winget install nim.nim
# macOS
brew install nim
# Linux
curl https://nim-lang.org/choosenim/init.sh -sSf | sh
```

`nim help robot.nims` lists the tasks. More about the installation, and what to do
without nim, is in [docs/source/developer/nim.rst](docs/source/developer/nim.rst).

### Setup Frontend Development Environment

In the root directory run the following command to install all necessary 
node packages.

```shell
npm install
```

## Start the local database

```shell
nim database robot.nims
```

Migrate the database either using the PyCharm `Run manage.py task` Tool
from the Tools Menu or in the terminal using the following command:

```shell
uv run python web/manage.py migrate --settings=settings.local
```


## Create a superuser account

```shell
uv run python web/manage.py createsuperuser --settings=settings.local
```

follow the instructions to create an admin superuser. 


## Run the frontend webpack server

```shell
npm run start
```

## Run Django

Use the PyCharm Django runtime configuration to start Django in debug mode,
or start it in the terminal:

```shell
uv run python web/manage.py runserver --settings=settings.local
```

## Breakpoints in the SCSS

`web/static/styles/_milton.scss` holds milton's breakpoints, grid columns and
gaps, with a mixin for the same screens as the editors' responsive rules:

```scss
@use "milton";

.teaser {
  @include milton.screens("md") { flex-direction: column; }   // md and lower
}
```

It is generated from `MILTON_BREAKPOINTS` in
`web/settings/sections/milton.py`. After changing them, write it again and
commit it; CI fails while it is out of date.

```shell
nim milton_scss robot.nims
```

## Run the tests

```shell
cd web
uv run pytest
```


## Documentation

`docs/` holds the editor guide, a Sphinx project for the people who manage
the site's content. It includes milton's guide to its plugins, copied from
the installed milton on every build. Write the site's own chapters in
`docs/source/content/`. Pages for developers about the site's own plugins are in
`docs/source/developer/`; staff can read them as well.

The built pages are not committed: they are built on your machine and
uploaded to the server, where staff open them at `/admin/docs/`.

| Task | Command |
|---|---|
| Build into `docs/build/html` | `nim build_docs robot.nims` |
| Preview with live reload on http://localhost:8001 | `nim docs_live robot.nims` |
| Build and upload to the server | `nim deploy_docs robot.nims` (or `... live`) |

The local Django site serves the last build at
http://localhost:8000/en/admin/docs/ as well. The tasks install the `docs`
dependency group on the fly (`uv run --group docs`).

On the server the guide lives in its own storage folder (`<storage>/docs`,
mounted at `/var/www/docs`), set up by `nim create_and_link_statics`
together with media and static.


## Setup permissions to the online system:

In order to interact with the online system you need to setup your permission on the server.

Do you already have a SSH key?
Try this command first
```shell
cat ~/.ssh/id_rsa.pub
```
if your console displays a long code beginning with ssh-rsa then you already have a key, otherwise run the
following command. Type enter twice, make sure NOT to enter a passphrase.

```shell
ssh-keygen -t rsa
```
Once you have your key, register it with the server:

```shell
nim add_ssh_key robot.nims
```

The task uses `~/.ssh/id_ed25519.pub` if you have one, otherwise `~/.ssh/id_rsa.pub`.

## Deploy code changes to the Server

Have you made changes to the css, html, or python code. Then deploy these changes to the server.

```
nim deploy robot.nims
```

## nim robot commands

The tasks need [nim](#install-nim). They are in `robot.nims`, the servers in `robot.settings.nims`. A task
runs against the `dev` environment unless you name another one:

```shell
nim deploy robot.nims
nim deploy robot.nims live
nim manage robot.nims live "showmigrations"
```

A name that is not an environment stops the task, so a typo never ends up on `dev`.

The Django secret key is not part of the code. `create_dokku_app` creates one
on the server and stores it as the app's `DJANGO_SECRET_KEY` config value;
without it the app does not start. Local development and tests use a fixed,
insecure key from `settings/local.py`.

| Task | What it does |
|---|---|
| `create_dokku_app`, `add_ssh_key`, `create_and_link_database`, `create_and_link_statics`, `create_domain`, `deploy`, `configure_letsencrypt` | Set up a new server, in this order; the certificate needs a deployed app |
| `build_docs`, `docs_live`, `deploy_docs` | Build, preview and upload the editor guide |
| `set_secret_key` | Give the app a new Django secret key; logs every user out |
| `localinit` | Add the git remote of the environment |
| `deploy` | Push the environment's `branch` to its dokku app; shows memory and disk before, and the full status after |
| `status` | Memory, disk, load, running apps, and this app's containers, database, certificate, response, last backup and monitoring. Lines with `!` need attention |
| `manage`, `logs_web`, `create_remote_superuser`, `freeze`, `prune` | Work on the running app |
| `create_backup` | Export the server's database and download it to `data/backups` |
| `pull_media_and_data` | Replace the local media and database with the server's |
| `deploy_media_and_data` | Replace the server's media and database with the local ones; asks for the environment's name and keeps an export of the old database on the server |
| `transfer` | Copy media and database from one server to another, with the same safeguards: `nim transfer robot.nims dev live` |
| `clear_remote_db` | Empty the server's database; asks for the environment's name and keeps an export |
| `install_backups`, `configure_backups`, `run_backup`, `schedule_backups`, `list_backups` | Nightly backups of database and media to a storage elsewhere (`server/`), set up in this order. `configure_backups` asks for the storage address, keys and password, tries them out and saves them on the server |
| `start`, `database`, `stop`, `update`, `create_superuser` | Local database, migrations and admin user |
| `create_local_backup`, `import_local_backup`, `drop_local_db` | Local database dumps |

## Skills for Claude Code

`.claude/skills/` holds step-by-step instructions for work on the server, on
the project's versions, styles, plugins and documentation. Claude Code uses them when a request fits, or when you
type the name, e.g. `/deploy`. They are readable as checklists without it, too.

| Skill | For |
|---|---|
| `server-setup` | A fresh VM with Dokku and its plugins, the app, the first deploy |
| `deploy` | Checks before and after a deploy, rollback |
| `dokku-upgrade` | Dokku, plugins and Docker on a server shared with other projects |
| `postgres-upgrade` | PostgreSQL, locally and on the server |
| `go-live` | Moving a staging site with its content to the client's live server |
| `backup-restore` | Backups, restoring, copying data, moving to another server |
| `client-backups` | Nightly encrypted backups of database and media, and restore tests |
| `monitoring` | Have the central monitoring watch the site and its server |
| `server-troubleshooting` | Finding the cause when the site is down or broken |
| `disk-space` | What fills the server's disk, and what can be deleted safely |
| `update-packages` | Python and npm packages, the Python version |
| `scss-styles` | Class names without BEM, general and nested rules, new components |
| `wysiwyg-styles` | Text styles that look the same in the text editor and on the site |
| `plugin-styles` | Types, themes and templates for milton's plugins |
| `plugin-development` | CMS plugins of the project's own, with permissions and tests |
| `documentation` | Docs for editors and developers: writing, preview, build, deploy |
