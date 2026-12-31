---
name: go-live
description: Move a site with its content from one server to another where the app is already deployed, typically from staging or dev to a client's live server. Covers the database that the first deploy has already filled with tables, the safe order, the domain, accounts and the final checks. Use for "go live", "launch", "put staging on the live server" or "move the content to the client's server".
---

# Go live: staging to the client's server

The first deploy on the new server runs `migrate`, so its database is **not
empty**: it has all tables, permissions and a default site, perhaps a superuser
too. Importing a dump on top of that fails or mixes both. The database has to be
emptied first. `nim transfer` does this, in this order:

1. downloads media and database of the source to `data/transfer/`
2. asks for the name of the target environment
3. copies the media to the target
4. exports the target's database to `<storage>/backups/{{ cookiecutter.project_slug }}_before_<time>.dump`
5. stops the app, **empties the database**, imports the dump
6. runs `migrate`, removes files the database does not know, starts the app

So do not empty anything by hand before a transfer.

## 1. Is it safe to overwrite the target?

Look what is there:

```shell
ssh root@<live ip> "echo 'select (select count(*) from cms_page) as pages, (select count(*) from filer_file) as files, (select max(last_login) from auth_user) as last_login' | dokku postgres:connect {{ cookiecutter.project_slug }}_db"
```

- No pages, no files: a fresh deploy. Go on.
- **Content or recent logins:** someone works there already. Stop and show the
  user the numbers. A transfer replaces everything. The database is exported
  first, but media files that only exist on the target are deleted, so copy
  `<storage>/media` as well (`backup-restore` skill).

This direction is for the launch. Once the client edits on live, content only
ever goes from live to staging.

## 2. Prepare

- [ ] `live` is an environment in `robot.settings.nims`, and its domains are in
      `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.
- [ ] The live server is set up and the app is **deployed** (`server-setup`).
      `transfer` needs a deployed app. Do not create a superuser on live: it
      would be replaced.
- [ ] Both servers run the same release, or live the newer one. Older code on
      live does not fit the staging database.
- [ ] PostgreSQL on live is not older than on staging
      (`dokku postgres:info {{ cookiecutter.project_slug }}_db --version` on both).
- [ ] `data/transfer/` is empty. Files left from an earlier transfer would be
      copied to the client.
- [ ] Editors know from when on they must not change anything on staging.

## 3. Transfer

The user runs this in their own terminal and types the environment's name:

```shell
nim transfer robot.nims dev live
```

If it stops halfway, the app on live stays stopped, because its database is
incomplete. Fix the cause and run it again. To go back to the state before,
import the `_before_` dump ("Restore a dump on the server" in `backup-restore`).

**Only a dump file, no access to the source server?** Copy it to the live server
and follow "Restore a dump on the server"; it empties the database too. To only
empty the database: `nim clear_remote_db robot.nims live`.

## 4. What came along from staging

The dump contains everything, including things that are wrong on live:

- [ ] **Site:** in the admin under Sites, set domain and name to the live domain.
      Django uses it for the sitemap and for links in mails.
- [ ] **`META_SITE_DOMAIN`** in `web/settings/base.py` has the live domain. It
      comes from the code and not from the database.
- [ ] **Accounts:** staging's users and passwords work on live now. Deactivate
      test accounts, give the client their own, and set new passwords for the
      superusers.
- [ ] **robots.txt:** rules that keep search engines off staging have to go
      (admin, Robots). Open `https://<domain>/robots.txt`.
- [ ] **Links:** absolute links to the staging domain in texts and link plugins.
      Search the pages for it.
- [ ] Test entries in forms, and personal data that does not belong on the
      client's server.

## 5. Launch

1. Check live before the DNS change:
   `curl -sI -H "Host: <domain>" http://<live ip>/`
2. The client changes the DNS records.
3. When the domain resolves to the live server:
   `nim configure_letsencrypt robot.nims live`
4. `nim deploy_docs robot.nims live`
5. Open pages in every language, look at images, send each form, log in as an
   editor and save a page.
6. Set up backups **on launch day** (`client-backups` skill).
7. Add the server and the live domain to the monitoring (`monitoring` skill).
8. Staging stays, but should not be found by search engines.
9. Delete `data/transfer/` locally. It is a copy of the client's data.

On a server that belongs to the client, agree who does system updates and who
has access.
