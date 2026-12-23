---
name: postgres-upgrade
description: Upgrade PostgreSQL for this project, locally in docker compose and on the Dokku server, for minor and major versions. Use when asked to update Postgres, when local and server versions differ, or when a Postgres container refuses to start after its image tag was changed.
---

# Upgrade PostgreSQL

**A major version (18 to 19) cannot read the data files of another one.**
Changing only the image tag does not upgrade anything: the container refuses
to start, or starts with an empty database. The data has to be carried over.
A minor version (18.1 to 18.2) only needs the new image and a restart.

## Where the version is set

| File | What |
|---|---|
| `docker-compose.yml` | image tag, and the volume |
| `.gitlab-ci.yml` | the `postgres` service of the tests |
| `robot.nims`, task `create_and_link_database` | `--image-version` for **new** databases |
| the server | the running service; changing `robot.nims` does not touch it |

## Order for a major version

1. Check that Django and `psycopg2` support the new version (release notes), and
   that its `.0` release is not brand new.
2. Local, then the tests, then CI.
3. The dev server, then live.

Keep the time between local and server short. Dumps go from an older to a newer
version, not back: while local is newer, `nim pull_media_and_data` works, but
`nim deploy_media_and_data` may fail after it has already emptied the server's
database. Do not use it in between. The same goes for `nim transfer` from a
newer to an older server.

## Local: major version

1. Write down the version and some row counts for the comparison:

   ```shell
   docker compose up -d db
   docker compose exec -T db psql -U postgres -d {{ cookiecutter.project_slug }}_db -c "select version()" -c "select (select count(*) from cms_page) as pages, (select count(*) from cms_cmsplugin) as plugins, (select count(*) from filer_file) as files, (select count(*) from auth_user) as users"
   ```

2. Make a dump and check that it can be read:

   ```shell
   nim create_local_backup robot.nims
   docker compose exec -T db pg_restore --list /backups/exported.dump
   ```

   Copy `data/backups/exported.dump` to a name with the version and date. Other
   tasks overwrite `exported.dump`.

3. `docker compose down`. **Never with `-v`**: that deletes the volume.

4. In `docker-compose.yml` change the image tag **and give the volume a new
   name** in both places, for example `{{ cookiecutter.project_slug }}_pg19_data`. The old
   volume stays as it is and is the way back. From 18 on the volume is mounted at
   `/var/lib/postgresql`; up to 17 it was `/var/lib/postgresql/data`.

5. Start the new version and import:

   ```shell
   docker compose up -d db
   docker compose exec -T db pg_isready -U postgres
   nim import_local_backup robot.nims
   nim update robot.nims
   uv run pytest web --create-db
   ```

6. Repeat the query from step 1 and compare. Open the site and the admin.

7. Change `.gitlab-ci.yml` and `robot.nims` to the same major, and commit all
   three files together.

**Way back:** restore the old `docker-compose.yml` and start it. Remove the old
volume (`docker volume ls`, `docker volume rm <name>`) only later, and only if
the user agrees.

Other developers have to do steps 1 to 6 on their machines too, or start with an
empty database and run `nim pull_media_and_data robot.nims`. Tell the user.

## Local: minor version

```shell
docker compose pull db
docker compose up -d db
```

## Server: look first

```shell
ssh root@<ip> "dokku postgres:info {{ cookiecutter.project_slug }}_db; dokku postgres:links {{ cookiecutter.project_slug }}_db; dokku plugin:list | grep postgres; dokku postgres:help upgrade; df -h /var/lib/dokku; uname -m"
```

Touch only `{{ cookiecutter.project_slug }}_db`. Other services on the server belong to other
projects. If `postgres:links` shows more than this app, those apps go offline
too: ask first.

## Server: minor version

Make a backup (`nim create_backup robot.nims <env>`), then on the server:

```shell
dokku postgres:upgrade {{ cookiecutter.project_slug }}_db
```

Without a version it moves to the newest release of the **same** major that the
plugin ships. The site has no database for a few seconds.

## Server: major version

This needs version 2.x of the postgres plugin; `postgres:help upgrade` must list
`--definition` and `--restart-apps`. With an older plugin, update it first
(`dokku-upgrade` skill).

The upgrade stops the linked apps, carries the data over, starts them again, and keeps the old data beside the new. If it fails, the plugin puts
the service back on the old version. It needs free disk space of at least the
size of the data (`du -sh /var/lib/dokku/services/postgres/{{ cookiecutter.project_slug }}_db`).

1. **Backup.** `nim create_backup robot.nims <env>`, copy the file to a dated
   name, and check it with `pg_restore --list` as above. A local import of this
   very dump into the new version is the best test there is.

2. **Rehearse on a copy**, on the server. The site stays online:

   ```shell
   dokku postgres:clone {{ cookiecutter.project_slug }}_db {{ cookiecutter.project_slug }}_rehearsal
   time dokku postgres:upgrade {{ cookiecutter.project_slug }}_rehearsal --definition postgres-19 --restart-apps
   dokku postgres:info {{ cookiecutter.project_slug }}_rehearsal --version
   ```

   The time it takes is the downtime to expect. Compare row counts through
   `dokku postgres:connect`. Then remove the copy with
   `dokku postgres:destroy {{ cookiecutter.project_slug }}_rehearsal`; check the name twice.

3. **Ask for a yes**: environment, from and to version, downtime. Editors must
   not work in the CMS meanwhile.

4. **Fresh backup, then upgrade:**

   ```shell
   dokku postgres:upgrade {{ cookiecutter.project_slug }}_db --definition postgres-19 --restart-apps
   ```

   Up to version 18 the plugin copies the data with `pg_upgrade`. Where that is
   not available it asks whether to export and import instead: onto version 19
   (as of December 2026), on arm64, and with postgis or pgvector images. That way
   works too but takes longer; the rehearsal shows which one it is. Do not add `--force` just to avoid the
   question.

5. **Check**, and refresh the planner's statistics:

   ```shell
   dokku postgres:info {{ cookiecutter.project_slug }}_db --version
   echo 'ANALYZE;' | dokku postgres:connect {{ cookiecutter.project_slug }}_db
   ```

   Compare the row counts, open the site, log in to the admin, save a page, and
   read `nim logs_web robot.nims <env>`.

6. **Clean up after a few days**, if the user agrees. This deletes the old data:
   `dokku postgres:upgrade-cleanup {{ cookiecutter.project_slug }}_db`.

**Way back after a successful upgrade:** the backup from step 4, imported into a
service of the old version. Everything saved since then is lost, which is why
step 5 comes right away.

If the plugin cannot be updated, the plugin's README describes the manual way
(export, new service, import, link). The new service then has another name, but
`robot.nims` expects `{{ cookiecutter.project_slug }}_db` in all its data tasks, so they have to
be changed too.
