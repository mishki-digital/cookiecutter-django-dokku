---
name: backup-restore
description: Back up and restore this project's database and media, test that a backup works, copy content between local, dev and live, or move the site to another server. Use before risky changes, after data loss, and for any "copy the data from A to B" request.
---

# Back up, restore and move data

The site's data is in two places, and both are needed: the **database**
(`{{ cookiecutter.project_slug }}_db`) and the **media files** (`<storage>/media` on the server,
`local/local_media/` locally). Code is in git, static files are generated.

## Which task moves data where

| Task | From | To | Overwrites |
|---|---|---|---|
| `nim create_remote_backup robot.nims [env]` | server | file on the server | the previous file |
| `nim create_backup robot.nims [env]` | server | `data/backups/{{ cookiecutter.project_slug }}_<env>_backup.dump` | the previous file |
| `nim create_local_backup robot.nims` | local | `data/backups/exported.dump` | the previous file |
| `nim import_local_backup robot.nims` | `exported.dump` | local | **local database** |
| `nim pull_media_and_data robot.nims [env]` | server | local | **local database and media** |
| `nim deploy_media_and_data robot.nims [env]` | local | server | **server database and media** |
| `nim transfer robot.nims <from> <to>` | server | server | **database and media of `<to>`** |
| `nim clear_remote_db robot.nims [env]` | | server | **deletes the server database** (exports it first) |

- Say in words what will be overwritten ("this replaces the content of live
  with the content of dev") and get a yes before any task that overwrites data.
- These tasks and `clear_remote_db` ask for the environment's name. The
  user types it in their own terminal. Never pipe the answer in.
- `deploy_media_and_data` and `transfer` export the target's database first, to
  `<storage>/backups/{{ cookiecutter.project_slug }}_before_<time>.dump` on the server. They stop
  the app, empty the database, import, migrate and start the app again. The
  **media files** of the target are not saved: copy them first if they matter.
- Media files are added and replaced but not deleted by the copy. Afterwards
  `cleanup_filer_orphans` deletes files that the new database does not know.
- Dumps go from an older to a newer PostgreSQL, not back. Compare the versions
  first (`postgres-upgrade` skill).

## Make a backup

The file name is always the same, so give each backup a date at once:

```shell
nim create_backup robot.nims live
cp data/backups/{{ cookiecutter.project_slug }}_live_backup.dump data/backups/{{ cookiecutter.project_slug }}_live_$(date +%F_%H%M).dump
rsync -a root@<ip>:<storage>/media/ data/backups/media_live/
```

`data/backups/` is not in git. The files contain personal data and password
hashes: do not share them, and delete old ones.

## Test a backup

A backup counts once it has been restored. This uses a separate local database
and leaves the normal one alone:

```shell
docker compose up -d db
docker compose exec -T db createdb -U postgres restoretest
docker compose exec -T db pg_restore -U postgres -O -x -d restoretest /backups/<file>.dump
docker compose exec -T db psql -U postgres -d restoretest -c "select (select count(*) from cms_page) as pages, (select count(*) from filer_file) as files, (select max(changed_date) from cms_page) as last_change"
docker compose exec -T db dropdb -U postgres restoretest
```

(`data/backups/` is `/backups` in the container.) The numbers and the date of the
last change have to be plausible.

## Restore a dump on the server

A deployed app always has tables, even on a new server, because each deploy runs
`migrate`. So the database is emptied before the import.

This replaces the content of the environment. Get a yes for the environment and
the exact file.

1. Back up the current state, even if it is broken.
2. `scp data/backups/<file>.dump root@<ip>:<storage>/backups/restore.dump`
3. On the server:

   ```shell
   dokku ps:stop {{ cookiecutter.project_slug }}
   echo 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;' | dokku postgres:connect {{ cookiecutter.project_slug }}_db
   dokku postgres:import {{ cookiecutter.project_slug }}_db < <storage>/backups/restore.dump
   dokku ps:start {{ cookiecutter.project_slug }}
   ```

4. If the dump is older than the code: `nim manage robot.nims <env> "migrate"`.
5. If media files are missing too:
   `rsync -a data/backups/media_live/ root@<ip>:<storage>/media/`
6. Check pages, images and the admin login.

To recover only a single page or a few files, do not restore everything. Import
the dump locally and copy the content by hand.

## Automatic backups

Nothing runs automatically until it is set up: see the `client-backups` skill.

## Move to another server

This is for moving a running site to new hardware. For the launch of a staging
site on a client's server use `go-live`.

1. A day ahead, lower the TTL of the DNS records.
2. Add the new server as its own environment in `robot.settings.nims` and set it
   up with the `server-setup` skill, up to and including the deploy, without the
   certificate. Its PostgreSQL must not be older than the old server's.
3. Delete what an earlier transfer left in `data/transfer/`, or those files are
   copied as well.
4. Rehearse: `nim transfer robot.nims <old> <new>`. Check the new server without
   DNS: `curl -sI -H "Host: <domain>" http://<new ip>/`.
5. For the real move, editors stop working. Transfer again, then change the DNS
   records.
6. When the domain resolves to the new server:
   `nim configure_letsencrypt robot.nims <new>`. Visitors see a certificate
   error until then, so do it right away.
7. Create the superuser only if needed (users came with the database), upload
   the editor guide with `nim deploy_docs robot.nims <new>`, and set up the
   backups again.
8. Keep the old server for a week or two. Before it is deleted, ask, and check
   that no other project runs on it (`dokku apps:list`).
