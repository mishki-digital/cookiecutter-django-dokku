---
name: client-backups
description: Set up regular, automatic, encrypted off-site backups of a client's site (database and media), agree on schedule and retention with the client, monitor them, and prove that they can be restored. Use when a client asks for backups, when a site goes live, or to check whether existing scheduled backups still work.
---

# Regular backups for a client

`server/backup.sh` runs on the server every night. It exports the database, sends
it with the media files to a storage elsewhere, and deletes expired backups.
It uses restic: encrypted, and only changes are transferred, so a large media
folder is copied once and not every night.

For a single backup before a risky change use `backup-restore`.

## 1. Agree with the client

| Question | Default |
|---|---|
| How much work may be lost? | One day (nightly at 2:30) |
| How far back? | 7 days, 5 weeks, 12 months |
| Where to? | An S3 bucket or SFTP storage with **another provider or account** than the server, in the EU if the client needs that |
| Who pays, who owns the account? | The client |
| Who gets the alert, who restores, how fast? | Write it down |

Personal data deleted on the site stays in the backups until they expire. The
client should know that, and may need a data processing agreement with the
storage provider.

VM snapshots of the hosting provider are a good addition but no replacement:
they are in the same account and restore only the whole server.

## 2. Install

```shell
nim install_backups robot.nims live
nim configure_backups robot.nims live
```

`configure_backups` asks questions, so **the user** runs it in their own
terminal. Do not ask for the values in the chat, do not pipe them in, and do not
print `/etc/{{ cookiecutter.project_slug }}-backup.env`, where they are saved.

| Question | Answer |
|---|---|
| Storage address | Hetzner: `fsn1`, `nbg1`, `hel1` or the bucket's URL. Other S3: the `https://` address. SFTP: `sftp:user@host:/folder` |
| Bucket | One that exists already; it is not created |
| Folder in the bucket | Enter for `{{ cookiecutter.project_slug }}/<environment>`. Each is a separate backup with its own password, so projects can share a bucket. Never use one folder for two |
| Access key, secret key | A key that is allowed to use this one bucket only. The secret is not shown |
| Backup password | Enter creates a new one and shows it once |
| Monitor URL | Optional, see below |

The answers are tried out before they are saved. If something is wrong, nothing
changes. Run the task again to change a single value, such as a new key: Enter
keeps the others.

- **Keep the backup password in a password manager.** Without it no backup can
  ever be read, and the copy on the server is gone when the server is. It cannot
  be changed with this task once there are backups.
- For SFTP, root on the server needs an SSH key that the storage accepts, and has
  to connect once by hand to accept the host key.
- The monitor URL is recommended. A monitor that expects a ping every day also
  notices when the server or cron is not running at all. It also gets an alert
  when a backup or the weekly check fails.

## 3. First run, then the schedule

```shell
nim run_backup robot.nims live
nim list_backups robot.nims live
nim schedule_backups robot.nims live
```

Do the restore test below before telling the client that backups are active. The
next day, check that the night's run is in the list, or in
`journalctl -t {{ cookiecutter.project_slug }}-backup` on the server.

Several projects on one server start at the same time. Change the minute in
`server/backup.cron` for each and run `schedule_backups` again.

## 4. Restore test

At setup and then every few months. It does not touch the running site. On the
server, with enough free disk space:

```shell
{{ cookiecutter.project_slug }}-backup restore /root/restore-test
find /root/restore-test -name database.dump -exec ls -l {} +
```

Download the dump to `data/backups/` and test it as described under "Test a backup"
in `backup-restore`. Compare the media with the live folder
(`du -sh`). Then delete `/root/restore-test` and the local copy, and
note the date and result for the client.

## 5. Real restore

1. `{{ cookiecutter.project_slug }}-backup list`, and agree with the user on the snapshot.
2. `{{ cookiecutter.project_slug }}-backup restore /root/restore <snapshot id>`
3. Database: follow "Restore a dump on the server" in `backup-restore`, with
   `/root/restore<storage>/backups/scheduled/database.dump` as the dump.
4. Media: `rsync -a /root/restore<storage>/media/ <storage>/media/`

If the server itself is lost: set up a new one (`server-setup`) and deploy, run
`nim install_backups` and `nim configure_backups` with the same storage, folder
and password, and start at step 1. The code comes from git.

## Checking an existing setup

```shell
nim list_backups robot.nims live
ssh root@<ip> "cat /etc/cron.d/{{ cookiecutter.project_slug }}-backup; journalctl -t {{ cookiecutter.project_slug }}-backup -n 40 --no-pager; df -h"
```

`nim status` shows the time of the last successful upload, and warns when it is
too old or the weekly check failed. The newest backup should be less than a day old. A list that looks right does
not replace the restore test.

## Only the database?

The postgres plugin can send dumps to S3 without this script
(`dokku postgres:backup-schedule`, see its `postgres:help`). It does not include
the media files, so it is rarely enough for a CMS.
