---
name: monitoring
description: Get this site and its server watched by the central monitoring (Beszel for servers, Gatus for websites), so that somebody is told when the site is down, the disk is full or the certificate runs out. Use after the first deploy, at go-live, for a new server or domain, or when `nim status` says that the monitoring does not check the site.
---

# Monitoring

The monitoring runs on a server of its own and is a **separate project** with
its own `robot.nims`. This project holds neither its address nor its passwords.
Ask the user where that folder is, and read its README. Without such a project,
any uptime service can check the site instead.

| What | Watched by | Set up |
|---|---|---|
| CPU, memory, disk, containers | Beszel, through an agent on the server | Once per server. New apps on it show up by themselves |
| Website answers, response time, certificate | Gatus, from outside | Once per site |
| New release works | Dokku calls `/health/` during the deploy (`app.json`) | Part of this project |
| Nightly backup ran | `HEALTHCHECK_URL` in the backup's settings | `client-backups` skill |

## What is missing?

```shell
nim status robot.nims <env>
```

The line `Monitoring` shows whether the server has the agent, and when Gatus last
opened the site. It looks for Gatus in the app's nginx log, so wait a minute after a
change. If another service checks the site, ignore the warning.

## A new server

In the **monitoring project**, not here:

1. Add the server to `servers` in its `robot.settings.nims`. Choose the name
   well: changing it later deletes the history.
2. Run its task `deploy`, then `install_agent` with the name of the server. The
   agent connects out, so no port has to be opened.

On a client's server, ask first whether they agree to the agent.

## A new site or domain

After the first deploy, once `https://<domain>/` answers with a valid
certificate. In the **monitoring project**:

1. Run its task `find_sites`. It lists the apps on all watched servers that are
   not checked yet, and adds them after a confirmation.
2. Run its task `deploy`.

After a change of domain, for example at go-live, change the address in `sites`
of its `robot.settings.nims` and deploy. If staging goes away, remove it there first,
or it raises an alert.

## `/health/`

Answers `200 ok` when the settings and `urls.py` load and the database answers,
otherwise an error (`common/middleware.py`). It accepts every host name, because
Dokku calls the container by its ip. If it fails during a deploy, the old
version stays online.

It does not render a page. Gatus should therefore check the home page, which also
covers templates, nginx and the certificate.
