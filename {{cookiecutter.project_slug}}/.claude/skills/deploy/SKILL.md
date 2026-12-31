---
name: deploy
description: Deploy this project to its Dokku server, with checks before and after, and roll back a bad release. Use when asked to deploy, release, ship or publish the site, or to undo a deploy.
---

# Deploy

`nim deploy robot.nims [env]` pushes the environment's `branch` (see
`robot.settings.nims`) to Dokku. Dokku builds the `Dockerfile`, runs the
migrations, switches over to the new container and then runs `collectstatic`
(`app.json`).

Without an environment name it deploys to `dev`. Deploy to any other
environment only if the user named it.

## Before

Only **committed** work on that branch is deployed.

```shell
git status --short
git log --oneline -5
uv lock --check
uv run python web/manage.py makemigrations --check --dry-run --settings=settings.local
uv run python web/manage.py milton_scss web/static/styles/_milton.scss --check --settings=settings.local
docker compose up -d db        # the tests need the local database
uv run pytest web
```

- **Styles or scripts changed?** The server does not build the frontend. Run
  `npm run build` and commit `web/static/dist/`, or the old styles stay online.
- **New migrations?** Read them. They run while the old code is still serving
  visitors, so removing or renaming a column breaks the old version for a
  moment, and makes a rollback hard. Split such a change: first deploy code that
  no longer uses the column, then remove it.
- **New migrations on an environment with real content?** Make a backup first
  (`backup-restore` skill).

Write down the release that is online now, for a rollback:

```shell
git ls-remote dokku@<ip>:{{ cookiecutter.project_slug }}
```

## Deploy

```shell
nim deploy robot.nims
nim deploy_docs robot.nims     # only if docs/ or the milton version changed
```

The task shows memory and disk first, and the full `nim status` at the end. If a
line with `!` about disk or memory appears at the start, tell the user.

Before Dokku switches over, it opens `/health/` in the new container (`app.json`),
which needs working settings, `urls.py` and database.

If the build, a migration, the start of the container or this check fails, Dokku
keeps the old version online. Read the output from the first error down; `dokku
logs:failed {{ cookiecutter.project_slug }}` on the server shows it again.

## After

Read the status at the end of the deploy (again: `nim status robot.nims [env]`)
and mention every line with `!`.

```shell
curl -sI https://<domain>/
nim manage robot.nims "showmigrations --plan"
nim logs_web robot.nims
```

Open the home page, one page that changed, and the admin login. A `200` alone
does not show missing styles.

`nim manage` puts its command between double quotes, so the command itself
cannot contain any.

## Roll back

1. Did the bad release add migrations? A rollback of the code does not undo
   them. If the old code cannot work with the new tables, migrate back **while
   the new release is still online**, because only its code knows how:
   `nim manage robot.nims <env> "migrate <app> <previous migration>"`.
   This can delete data: make a backup and ask first.
2. Push the old commit. It overwrites what is on the Dokku remote, so confirm
   the environment and the commit with the user:

   ```shell
   git push --force dokku@<ip>:{{ cookiecutter.project_slug }} <good commit>:main
   ```

3. Check the site as above. Then revert the bad change on the branch as well,
   or the next deploy brings it back.
