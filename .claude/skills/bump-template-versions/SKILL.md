---
name: bump-template-versions
description: Raise a version pinned in this cookiecutter template (PostgreSQL, Python, uv, Django, django CMS, milton, npm packages) in every place it appears, and prove that a freshly generated project still works. Use when working on the template itself, not in a generated project.
---

# Raise a version in the template

This changes what **new** projects get. Existing projects are not touched; they
have their own skills for that (`postgres-upgrade`, `update-packages`).

`P` stands for the folder `{{cookiecutter.project_slug}}/`.

| What | Where |
|---|---|
| PostgreSQL | `P/docker-compose.yml`, `P/.gitlab-ci.yml`, `P/robot.nims` (`create_and_link_database`), `.github/workflows/ci.yml`, `.gitlab-ci.yml`, `README.md` |
| Python | `P/.python-version`, `P/pyproject.toml`, `P/Dockerfile`, `P/.gitlab-ci.yml`, `P/README.md`, `.github/workflows/ci.yml`, `.gitlab-ci.yml`, `README.md`, `test.py` |
| uv | `P/Dockerfile`, `P/.gitlab-ci.yml`, `requirements-dev.txt` |
| milton | `tag` in `P/pyproject.toml`, `README.md`; regenerate `P/web/static/styles/_milton.scss` |
| plugin-presets | `tag` in `P/pyproject.toml`, `README.md` |
| Python packages | `P/pyproject.toml`, `README.md` |
| npm packages | `P/package.json` |

Search for the old version afterwards (`git grep`), including the skills in
`P/.claude/skills/`, whose examples name versions.

A new PostgreSQL major also needs a postgres plugin for Dokku that supports it:
https://github.com/dokku/dokku-postgres (folder `datastore/`).

## Check

```shell
pip install -r requirements-dev.txt
pytest test.py
cookiecutter . --no-input --output-dir <empty folder> project_name=testproject
```

Then in the generated project, with a PostgreSQL of the new version running
(`docker compose up -d db`):

```shell
uv sync --locked
uv run python web/manage.py check
uv run python web/manage.py migrate
uv run python web/manage.py milton_scss web/static/styles/_milton.scss --check
uv run pytest web --create-db
```

Add an entry to `CHANGELOG.md`.

## Editing the skills in `P/.claude/skills/`

They are rendered by cookiecutter like every other file: use
`{{ cookiecutter.project_slug }}` for the name of the app, and avoid other double
braces, such as in `docker ps --format`. `test.py` checks that every `nim` task they
name exists. This repository is public: no addresses, names or hosts of real
servers.
