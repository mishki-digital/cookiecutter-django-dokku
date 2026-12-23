---
name: dokku-upgrade
description: Upgrade Dokku, its plugins, Docker or the operating system on a server that may also run other projects. Use when asked to update or upgrade Dokku or a Dokku plugin, or to patch the server. For the PostgreSQL version of a database use postgres-upgrade.
---

# Upgrade Dokku on a shared server

Treat the server as shared until the inventory shows otherwise: other apps on it
belong to other projects, and an upgrade affects all of them.

- **Do not run plain `dokku-update run`.** Without flags it also updates every
  plugin and rebuilds **every app**. A rebuild makes a new image from today's
  base images and packages, and an old project may not build any more.
- **One layer at a time**, with a check after each: Dokku, then plugins, then
  Docker, then apps. If all change at once, nobody can tell what broke.
- **Going back is not a normal step.** New versions migrate their settings on
  the first run. The way back is a snapshot of the VM.

Steps 1 to 3 change nothing apart from writing the inventory to `/root`.
Before step 4, show the user the apps found, the version jump, the expected
downtime and the backup, and wait for a clear yes.

## 1. Inventory

Run on the server as root, and keep the files for the comparison afterwards:

```shell
mkdir -p /root/dokku-upgrade && cd /root/dokku-upgrade
{ cat /etc/os-release; uname -m; dokku version; docker version; df -h; } > system.txt
dokku plugin:list > plugins.txt
dokku --quiet apps:list > apps.txt
for app in $(cat apps.txt); do echo "$app $(dokku ps:report $app --running)"; done > running.txt
for app in $(cat apps.txt); do dokku domains:report $app; done > domains.txt
dokku postgres:list > postgres.txt
for s in $(ls /var/lib/dokku/services/postgres); do echo "$s $(dokku postgres:info $s --version)"; done > postgres-versions.txt
dokku letsencrypt:list > certificates.txt
apt list --upgradable 2>/dev/null | grep -iE 'dokku|docker|containerd|nginx' > upgradable.txt
```

Then request every domain with `curl -sI` and note the status codes. A site that
was broken before the upgrade should not be blamed on it.

Look for: apps that are stopped on purpose (they must stay stopped), other
databases (redis, mysql, ...), little free disk space, an app with its own
`nginx.conf.sigil`, and plugins that did not come from the Dokku project.

## 2. Read what changes

Get the current version from https://github.com/dokku/dokku/releases. Then read
the migration guide of **every** minor version in between:
`https://dokku.com/docs/appendices/0.38.0-migration-guide/` and so on.

Known points; the guides are the authority:

| Version | Watch out for |
|---|---|
| 0.36 | `domains:clear` no longer sets the default domains again. Ubuntu 20.04 is deprecated |
| 0.37 | `DOKKU_DOCKERFILE_CACHE_BUILD` and `DOKKU_DOCKER_BUILD_OPTS` are gone |
| 0.38 | Many `DOKKU_*` variables become plugin settings, and the files with the apps' config move. Custom `nginx.conf.sigil` files must handle an empty listener list |
| 0.38.26 | **Skip this one.** It could bring back old config values that had been changed or removed. Go straight to a later version |
| 0.39 | Debian 11 is dropped. Redirects become built-in, and the redirect plugin has to go. Repositories with symlinks that point outside are refused. Custom nginx templates are restricted |

If the operating system is no longer supported, or the server is many versions
behind, recommend a new VM (`server-setup`) and moving the apps one by one
(`backup-restore`). It is safer than upgrading in place, and the old server stays
as the way back.

## 3. Backup

1. Ask the user to make a **snapshot of the VM** at the provider. This is the
   real way back.
2. Export every database, not only this project's:

   ```shell
   cd /root/dokku-upgrade
   for s in $(ls /var/lib/dokku/services/postgres); do dokku postgres:export $s > $s.dump; done
   ls -l *.dump
   ```

   No file may be empty. Do the same for other databases with their plugin.
3. Save Dokku's configuration:

   ```shell
   tar -czf config.tar.gz /home/dokku /var/lib/dokku/config /var/lib/dokku/data /var/lib/dokku/plugins
   ```

4. Copy the folder off the server. It holds secrets and personal data of all
   projects: keep it out of git, and delete it when the upgrade is settled.

## 4. Upgrade Dokku

Keep Docker where it is, so that no container restarts:

```shell
apt-mark hold docker-ce docker-ce-cli containerd.io
apt-get update
apt-get -s install dokku=<version>      # simulation: read what it would change
apt-get -y install dokku-update
dokku-update run --dokku-version <version> --skip-plugins --skip-rebuild
dokku version
```

`<version>` has no leading `v`. If Docker came from the distribution, the
package to hold is `docker.io`. If the simulation wants to remove packages,
stop and find out why.

Check now: compare `ps:report --running` with `running.txt`, request every
domain again, and run `nginx -t`. Do not go on while something differs.

## 5. Plugins

One at a time, with a check after each:

```shell
dokku plugin:update letsencrypt
dokku plugin:update postgres
```

- **postgres 1.x to 2.x** is a rewrite (September 2026) and needs Dokku 0.35 or
  newer. It does not change the PostgreSQL version of existing databases.
- Afterwards, move old connections from Docker links to networks. Docker 30
  removes links. It does not restart the apps:

  ```shell
  for s in $(ls /var/lib/dokku/services/postgres); do dokku postgres:link-migrate $s; done
  ```

## 6. Docker (only if needed)

This is the step with downtime for **every** site on the server. Agree on a time.
Go past Docker 29 only after `link-migrate` has run for all databases.

```shell
dokku ps:stop --all
apt-mark unhold docker-ce docker-ce-cli containerd.io
apt-get -y install --only-upgrade docker-ce docker-ce-cli containerd.io
dokku postgres:list
```

When the databases are running again, start only the apps that ran before:

```shell
awk '$2 == "true" { print $1 }' /root/dokku-upgrade/running.txt | xargs -n1 dokku ps:start
```

`ps:start --all` would also start apps that were stopped on purpose. If you skip
this step, remove the hold (`apt-mark unhold ...`) or tell the user that it is
still set; otherwise Docker gets no security updates.

## 7. Rebuild apps

Not needed for the upgrade itself, but the next deploy of each app will use the
new Dokku, so it is better to find problems now. Start with this project, dev
before live:

```shell
dokku ps:rebuild {{ cookiecutter.project_slug }}
```

Rebuild another project's app only if the user agrees to that app by name. Never
use `--all` or `--parallel`. If a build fails, the old container stays online.

## 8. Finish

- Compare all domains, running apps and certificates with the inventory.
- `dokku letsencrypt:cron-job` still reports the renewal job.
- Deploy this project once, to see that `git push` works.
- Report: old and new versions, what was checked, apps that were not rebuilt,
  and where the backups are. Remind the user to delete the snapshot and
  `/root/dokku-upgrade` after a few quiet days.

If something is broken and the cause is not clear within the agreed downtime,
restore the snapshot instead of downgrading packages. Content that editors
saved since the snapshot is lost, so tell the user before doing it.
