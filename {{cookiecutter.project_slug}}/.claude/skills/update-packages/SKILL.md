---
name: update-packages
description: Update this project's Python packages (Django, django CMS, milton, plugins), npm packages, or the Python version itself, safely and in small steps. Use for security updates, "update the dependencies", or a move to a new major version of Django or django CMS.
---

# Update packages

Python packages are managed with uv: ranges in `pyproject.toml`, exact versions
in `uv.lock`. Never use pip and never edit `uv.lock` by hand. Work on a branch.

## See what is there

```shell
uv tree --outdated --depth 1
npm outdated
git tag --list          # in a checkout of milton or plugin-presets, or look at their tags on GitHub
```

milton and plugin-presets come from git and are pinned to a tag, so uv never
reports a new version.

## Small updates (within the ranges)

```shell
uv lock --upgrade                         # or: uv lock --upgrade-package django
uv sync
git diff uv.lock
```

Then run all the checks below, and commit `uv.lock`.

## Major updates

One package per commit, and django CMS separately from Django.

1. Read the release notes of every version in between.
2. Check that the others allow it. Django is usually held back by django CMS and
   its plugins (`uv tree --invert --package django`). Stay on an LTS version of
   Django unless the user wants something else.
3. Change the range in `pyproject.toml`, then `uv lock` and `uv sync`. If uv finds
   no solution, its message names the package in the way. Do not override it.
4. For milton, change `tag` under `[tool.uv.sources]` and read its CHANGELOG. Then
   run `nim milton_scss robot.nims` and `npm run build`, and commit the results.
   For plugin-presets, change its `tag` and read its CHANGELOG.
5. Test the migrations with real content: `nim pull_media_and_data robot.nims`
   (it replaces the local data, so ask first), then `nim update robot.nims`.

## Python version

It is set in four places, which must agree: `.python-version`, `requires-python`
in `pyproject.toml`, `FROM` in `Dockerfile`, and `image` in `.gitlab-ci.yml`. The
uv version is in the last two as well. Afterwards run `uv lock` and `uv sync`, and
build the image: `docker build -t {{ cookiecutter.project_slug }}-test .`

## Checks

```shell
uv lock --check
uv run python -W default web/manage.py check --settings=settings.local
uv run python web/manage.py cms check --settings=settings.local
uv run python web/manage.py makemigrations --check --dry-run --settings=settings.local
uv run python web/manage.py milton_scss web/static/styles/_milton.scss --check --settings=settings.local
uv run pytest web
npm run build && npm run stylelint:ci
```

If `makemigrations --check` wants to create a migration inside an installed
package, do not create it. Report it.

The tests cover little of the editing interface. Open the site, edit a page with
a few milton plugins, upload an image, and publish.

Deploy to dev first (`deploy` skill). New migrations on live need a backup.
