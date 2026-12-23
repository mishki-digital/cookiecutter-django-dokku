---
name: disk-space
description: Find out what fills the disk of the Dokku server and free space without breaking other projects. Also explains the many "overlay" or container mounts that df -h lists. Use when the disk is full or filling up, when nim status warns about it, when a build fails with "no space left on device", or when someone asks whether Docker mounts, images or volumes can be deleted.
---

# Free disk space on the server

The server may run other projects. Looking is always fine. Before deleting
anything, show the user what will go, how much space it frees and whom it
affects, and wait for a yes.

## Reading `df -h`

```shell
df -h -x overlay -x tmpfs      # only the real disks
df -i /                        # inodes: "no space left" with free gigabytes
```

Without `-x`, `df` also lists a line like this for every running container:

```
overlay   80G   38G   42G   48%   /var/lib/docker/overlay2/3f9a.../merged
```

It is the container's view of its own files (the path can also contain
`rootfs/overlayfs`). All these lines show the **same** numbers as the disk they
are on, so they use no extra space, and unmounting them frees none. `shm` and
`tmpfs` are in memory.

Dozens of them are normal: every app and every database is a container. Compare:

```shell
df -h | grep -c overlay
docker ps -q | wc -l
```

- About the same: all is well. If that is more than expected, look through
  `docker ps` for old `dokku run` sessions and containers nobody knows.
- Clearly more mounts than containers: some were left behind. A planned reboot
  clears them. Do not unmount them by hand.

**Never delete anything inside `/var/lib/docker` or `/var/lib/containerd`.** It
damages running apps and Docker itself. Only use the commands below.

## Find the cause (read-only)

```shell
docker system df
du -xsh /var/lib/docker /var/lib/containerd /var/lib/dokku /var/www /var/log /home /root 2>/dev/null
du -sh /var/www/*/* /var/lib/dokku/services/postgres/* 2>/dev/null | sort -h | tail -n 15
find /var/lib/docker/containers -name '*.log*' -size +50M -exec ls -lh {} +
journalctl --disk-usage
```

`RECLAIMABLE` in `docker system df` is roughly what cleaning up would free. Ignore
it for volumes: "reclaimable" there only means that no container uses them now.

## Clean up

From harmless to delicate. Stop as soon as there is enough space.

| What | Command | Effect |
|---|---|---|
| Stopped containers, untagged images | `dokku cleanup` | Harmless |
| Build cache | `docker builder prune` | The next build of every app is slower |
| Package cache | `apt-get clean` | Harmless |
| System journal | `journalctl --vacuum-size=500M` | Older log entries are gone |
| Unused images | `nim prune robot.nims [env]` | Removes them for **all** projects; includes `dokku cleanup`. Running apps are not affected |
| Old dumps of this project | see below | They may be the only copy |
| Data kept after a PostgreSQL upgrade | `dokku postgres:upgrade-cleanup {{ cookiecutter.project_slug }}_db` | Removes the way back; only after the new version has proven itself |

**Dumps.** `nim transfer`, `nim deploy_media_and_data` and `nim clear_remote_db`
leave a `{{ cookiecutter.project_slug }}_before_<time>.dump` each time, and nothing deletes them:

```shell
ls -lht <storage>/backups
```

Keep the newest, and name the files to be deleted one by one. Leave `scheduled/`
alone: the nightly backup needs it. Dumps of other projects belong to them.

**A container log of several gigabytes** usually means an app that repeats the
same error. Find the error first. Dokku limits the logs of apps
(`dokku logs:report`), but not those of other containers.

## Do not use

- `docker volume prune`, `docker system prune --volumes`: volumes can hold the
  data of an app that happens to be stopped.
- `docker system prune -a` as a quick fix: it removes all of the above for every
  project at once.
- `rm` on media files. `nim manage robot.nims [env] "cleanup_filer_orphans --dry-run"`
  lists files that the CMS does not know; the same command without `--dry-run`
  deletes them.

## If the disk is completely full

Databases may already have stopped, because PostgreSQL cannot write. Free a little
space first with `apt-get clean` and `journalctl --vacuum-size=200M`, which need
no agreement with other projects, then go on as above. Afterwards check every
database (`dokku postgres:list`) and every site on the server, not only this one.

## Afterwards

Run `nim status robot.nims [env]` and tell the user how much was freed, what
caused it, and whether it will come back. If the media or databases simply grow,
cleaning only buys time: recommend a larger disk.
