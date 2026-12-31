---
name: server-troubleshooting
description: Find out why the deployed site is broken - 502, 500 or 400 errors, missing styles or images, failed deploys, uploads that are refused, expired certificates, or a site that is down after a reboot. Use when something is wrong on the Dokku server.
---

# Troubleshoot the server

Look before changing anything. All of this is read-only:

```shell
nim status robot.nims <env>
curl -sI https://<domain>/
nim logs_web robot.nims <env>
ssh root@<ip> "dokku ps:report {{ cookiecutter.project_slug }}; dokku logs:failed {{ cookiecutter.project_slug }}; dokku nginx:error-logs {{ cookiecutter.project_slug }}; dokku postgres:info {{ cookiecutter.project_slug }}_db --status; df -h; free -m; docker ps"
```

`dokku config:show` prints the secret key and the database password. Ask for
single values that are harmless, or for the names only:
`dokku config:keys {{ cookiecutter.project_slug }}`.

First question: is only this site down, or others on the server too? If all are
down, look at the disk, nginx (`nginx -t`) and Docker, not at the app.

| Symptom | Likely cause | What to do |
|---|---|---|
| 502 | The app is not running, or crashes at the start | Read the logs. `DJANGO_SECRET_KEY is not set`: `nim set_secret_key robot.nims <env>` |
| 502 after a reboot | Containers did not come back, or have new addresses | `dokku postgres:start {{ cookiecutter.project_slug }}_db` if it is stopped, then `dokku ps:restart {{ cookiecutter.project_slug }}` |
| 500 | An error in Django | The traceback is in `nim logs_web`. Often a missing migration: `nim manage robot.nims <env> "showmigrations"` |
| 400 | The domain is not in `ALLOWED_HOSTS` | Add it in `web/settings/prod.py`, deploy |
| 403 on forms or at login | The domain is not in `CSRF_TRUSTED_ORIGINS` | Add it with `https://`, deploy |
| Connection closed, no answer at all | Dokku does not know the domain | `dokku domains:report {{ cookiecutter.project_slug }}`, then `nim create_domain robot.nims <env>` |
| Pages without styles | `collectstatic` failed, or `media_static.conf` is missing | Look at the end of the deploy output, and at `/home/dokku/{{ cookiecutter.project_slug }}/nginx.conf.d/media_static.conf` |
| Old styles after a deploy | `web/static/dist/` was not built or not committed | `npm run build`, commit, deploy |
| Images missing after copying data | Only the database was copied | `backup-restore` skill |
| 413 on upload | The file is over the limit of nginx | `dokku nginx:set {{ cookiecutter.project_slug }} client-max-body-size 100m`, then `dokku proxy:build-config {{ cookiecutter.project_slug }}` |
| Certificate expired | No renewal job, or the renewal fails | `dokku letsencrypt:cron-job`, `/var/log/dokku/letsencrypt.log`, DNS and port 80; then `dokku letsencrypt:auto-renew {{ cookiecutter.project_slug }}` |
| Certificate does not cover a domain | The domain was added later | `dokku letsencrypt:enable {{ cookiecutter.project_slug }}` |
| `git push` refused: public key | Your key is not known to Dokku | `nim add_ssh_key robot.nims <env>` |
| Deploy fails at `uv sync --locked` | `uv.lock` does not match `pyproject.toml` | `uv lock`, commit |
| `no space left on device`, or `nim status` warns about the disk | Old images, build cache, dumps or logs | `disk-space` skill |
| Deploy fails at the check of `/health/` | The new release does not start, has an error in `urls.py`, or cannot reach the database. The old version stays online | `dokku logs:failed {{ cookiecutter.project_slug }}` on the server |
| Build is killed | Not enough memory | `free -m`, `dmesg`; add swap |
| Deploy hangs or says it is locked | An earlier deploy was interrupted | Make sure none is running, then `dokku apps:unlock {{ cookiecutter.project_slug }}` |

## Afterwards

Explain the cause, not only the fix. If something was changed by hand on the
server, say what, and put it into `robot.nims`, the settings or `app.json`, so
that the next server has it too.
