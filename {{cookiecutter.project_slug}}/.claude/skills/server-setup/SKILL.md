---
name: server-setup
description: Prepare a fresh VM with Dokku and the plugins this project needs (postgres, letsencrypt), then create the app on it and make the first deploy. Also covers adding this project to a Dokku server that already runs other apps. Use for a new server, a new environment such as "live", or when moving to another host.
---

# Set up a server

The `nim` tasks in `robot.nims` create everything that belongs to **this app**.
They expect a server where Dokku and two plugins are already installed; no
task does that part, so it is described here.

`<ip>`, `<env>` and `<domain>` come from `robot.settings.nims`. Tasks run
against `dev` unless an environment is named.

## 1. Before touching the server

- [ ] The environment exists in `robot.settings.nims`, with ip, email, domains
      and branch filled in. Do not leave an example value such as `0.0.0.0`.
- [ ] Its ip and every domain are in `ALLOWED_HOSTS`, and every domain with
      `https://` in `CSRF_TRUSTED_ORIGINS`, in `web/settings/prod.py`. The
      template only fills in the first server; a new "live" domain answers
      `400 Bad Request` until it is added.
- [ ] Every domain has an A record pointing to `<ip>` (`nslookup <domain>`). If
      there is an AAAA record, it must point to this server too.
- [ ] Ports 22, 80 and 443 are open in the provider's firewall.
- [ ] `ssh root@<ip>` works with a key. The tasks connect as `root`.
- [ ] `nim`, `ssh`, `scp` and `rsync` are on the local PATH. Windows does not
      come with `rsync`.

## 2. Look at the server first (read-only)

```shell
ssh root@<ip> "cat /etc/os-release; uname -m; free -m; df -h /; command -v dokku docker nginx; dokku apps:list"
```

- **Dokku is already there:** the server is shared. Do not run the installer
  again and do not upgrade anything on the way. Compare its plugins with step
  4, install only what is missing, and continue with step 5.
- **Something else uses port 80 or 443:** stop and ask.
- **Fresh server:** Dokku supports Ubuntu 22.04, 24.04 and 26.04, and Debian
  12 and 13, with at least 1 GB of memory. With less than 2 GB add swap,
  or image builds may be killed.

## 3. Install Dokku (fresh server only)

Run on the server, as root:

```shell
apt-get update && apt-get -y upgrade
apt-get -y install unattended-upgrades
[ -f /var/run/reboot-required ] && echo "reboot first"
```

Take the current version from https://github.com/dokku/dokku/releases, not from
memory, and pin it:

```shell
wget -NP . https://dokku.com/install/v<version>/bootstrap.sh
DOKKU_TAG=v<version> bash bootstrap.sh
dokku version
```

This takes 5 to 10 minutes and installs Docker and nginx as well. It also adds
the keys in root's `authorized_keys` to Dokku and sets the server's ip as the
global domain.

## 4. Plugins

`robot.nims` uses exactly two that are not part of Dokku:

| Plugin | Used by |
|---|---|
| postgres | `create_and_link_database`, all backup and data tasks |
| letsencrypt | `configure_letsencrypt` |

```shell
dokku plugin:install https://github.com/dokku/dokku-postgres.git --name postgres
dokku plugin:install https://github.com/dokku/dokku-letsencrypt.git
dokku plugin:list
```

The postgres plugin 2.x needs Dokku 0.35 or newer. Install other plugins only
when the project needs them. The redirect plugin is not worth starting with:
Dokku 0.39 replaces it with the built-in `proxy:redirect` commands.

## 5. Create the app

Run locally in the project folder. Add the environment to each task, for
example `nim create_dokku_app robot.nims live`. The order matters.

| # | Command | Notes |
|---|---|---|
| 1 | `nim create_dokku_app robot.nims` | Also creates `DJANGO_SECRET_KEY` on the server |
| 2 | `nim add_ssh_key robot.nims` | Skip it if `dokku ssh-keys:list` already shows your key; Dokku refuses duplicates |
| 3 | `nim create_and_link_database robot.nims` | The PostgreSQL major is set in this task and must match `docker-compose.yml` |
| 4 | `nim create_and_link_statics robot.nims` | Run it once: a repeated run stops at the mounts that exist already |
| | `ssh root@<ip> cat /home/dokku/{{ cookiecutter.project_slug }}/nginx.conf.d/media_static.conf` | Must show two `location` blocks. If it is empty, media and static files are not served |
| 5 | `nim create_domain robot.nims` | Replaces all domains of the app |
| 6 | `nim localinit robot.nims` | Optional: adds a git remote |
| 7 | `nim deploy robot.nims` | See the `deploy` skill |
| 8 | `nim configure_letsencrypt robot.nims` | **Only after a successful deploy**: Let's Encrypt fetches a file from the running app |
| 9 | `nim create_remote_superuser robot.nims` | Interactive: the user runs it in their own terminal |
| 10 | `nim deploy_docs robot.nims` | The editor guide at `/admin/docs/` |

If a certificate request fails, fix the cause (DNS, port 80) before trying
again. Failed attempts count towards Let's Encrypt's rate limits. For
experiments use `dokku letsencrypt:set {{ cookiecutter.project_slug }} server staging`.

To start with existing content instead of an empty site, skip step 9 and use the
`go-live` skill after the deploy.

## 6. Check the result

```shell
nim status robot.nims
curl -sI https://<domain>/
ssh root@<ip> "dokku ps:report {{ cookiecutter.project_slug }}; dokku postgres:info {{ cookiecutter.project_slug }}_db --version; dokku letsencrypt:list; dokku letsencrypt:cron-job"
```

- The site answers over https, and http redirects to it.
- The admin login page has its styles (static files are served).
- An image uploaded in the admin shows up on the site (media is served).
- On a shared server, the other sites still answer.

Then tell the user what is still open:

- **Backups.** Nothing is backed up automatically. Offer to set it up with the
  `client-backups` skill.
- **Monitoring.** Nobody is told when the site or the server fails, until both are
  added to the monitoring. Offer to do it with the `monitoring` skill.
- **Email.** `EMAIL_HOST` and the other email settings in
  `web/settings/base.py` are empty, so Django cannot send error mails yet.
- **SSH.** Turning off password logins is recommended. Ask first, and keep one
  session open while testing a second one, so that nobody is locked out.
