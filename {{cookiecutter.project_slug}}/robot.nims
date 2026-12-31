{% raw %}import base64
import os
import strformat
import strutils
import sequtils
import tables

mode = ScriptMode.Verbose

type
  Setting = object
    ip: string
    user: string
    project: string
    slug: string
    email: string
    domains: seq[string]
    storage: string
    branch: string

var settings: Setting
include "robot.settings.nims"

# Environment defaults to "dev". Pass an environment name as an extra
# argument to select another one, e.g.:  nim deploy robot.nims live
# Other extra arguments go to cmmd / param, e.g.:
#   nim manage robot.nims live "showmigrations"
var envName: string = "dev"
var envNames: seq[string]
var cmmd: string
var param: string

var extraArgs: seq[string]
var afterScript = false
for i in 1 .. paramCount():
    let p = paramStr(i)
    # Everything up to the script's name belongs to nim (task name, switches).
    if not afterScript:
        afterScript = p.endsWith(".nims")
        continue
    if conf.hasKey(p):
        envNames.add(p)
    else:
        extraArgs.add(p)

if envNames.len > 0:
    envName = envNames[0]
if extraArgs.len > 0:
    cmmd = extraArgs[0]
if extraArgs.len > 1:
    param = extraArgs[1]

settings = conf[envName]
echo &"** environment: {envName} **"

var ip: string = settings.ip
var user: string = settings.user
var project: string = settings.project
var slug: string = settings.slug
var email: string = settings.email
var domains: seq[string] = settings.domains
var storage: string = settings.storage
var branch: string = settings.branch
var remote_media_dir: string = &"{storage}/media"
var remote_static_dir: string = &"{storage}/static"
var remote_backup_dir: string = &"{storage}/backups"
var remote_docs_dir: string = &"{storage}/docs"

var connect: string = &"ssh -t {user}@{ip}"
var repo: string = &"dokku@{ip}:{slug}"


proc run(command: string) =
    let toRun: string = &"{connect} \"{command} && exit\" "
    exec toRun
    echo &"finished: \"{command}\""


proc local(command: string) =
    ## Runs one program on this machine. No pipes (|) or redirects (< >) here:
    ## on Windows nim starts the program without a shell, so they would be
    ## passed on as plain arguments. Inside run() the server's shell does them.
    let toRun: string = &"{command}"
    exec toRun
    echo &"finished: \"{command}\""


proc requireNoExtraArgs() =
    ## Stops a typo such as "nim deploy robot.nims lvie" from silently using dev.
    if extraArgs.len > 0:
        let unknown = extraArgs.join(" ")
        let known = toSeq(conf.keys).join(", ")
        quit(&"unknown environment or argument: {unknown}. Known environments: {known}", 1)


proc confirm(question: string, answer: string): bool =
    echo question
    echo &"To continue type {answer}"
    try:
        return readLineFromStdin() == answer
    except IOError:
        # No input to read (EOFError is an IOError): treat it as "no".
        return false


proc publicKeyPath(): string =
    ## Your public ssh key: id_ed25519.pub if there is one, else id_rsa.pub.
    for name in ["id_ed25519.pub", "id_rsa.pub"]:
        let path = getHomeDir() / ".ssh" / name
        if fileExists(path):
            return path
    quit("no public key found in ~/.ssh (id_ed25519.pub or id_rsa.pub), create one with ssh-keygen", 1)


proc media_path(): string =
    return fmt"""location /media  {{
            alias {remote_media_dir};
        }}

        location /static {{
            alias {remote_static_dir};
        }}"""


## ---------------------------------------------------------------- status

proc showStatus(brief: bool = false) =
    ## Runs server/status.sh on the server. Never raises, so that a status
    ## that cannot be shown does not stop a deploy.
    mode = ScriptMode.Silent
    try:
        # Encoded, so that the script needs no quoting and no copy on the server.
        let script = encode(readFile("server/status.sh").replace("\r", ""))
        let detail = if brief: "brief" else: "full"
        exec(&"ssh {user}@{ip} \"echo {script} | base64 -d | bash -s {slug} {storage} {domains[0]} {detail}\"")
    except CatchableError:
        echo &"** could not read the status of {envName} **"
    mode = ScriptMode.Verbose


task status, "show memory, disk, running apps and the state of this app":
    requireNoExtraArgs()
    showStatus()


## ---------------------------------------------------------------- server setup

task test_media_path, "print the nginx config for media and static files":
    echo media_path()


proc setSecretKey(restart: bool) =
    ## Creates a random Django secret key on the server and stores it as a
    ## config value of the app. The key never leaves the server.
    let flag = if restart: "" else: "--no-restart "
    run(&"openssl rand -hex 32 | xargs -I @@ dokku config:set {flag}{slug} DJANGO_SECRET_KEY=@@ > /dev/null")
    echo "DJANGO_SECRET_KEY set on the server"


task create_dokku_app, "create dokku app for this projekt":
    requireNoExtraArgs()
    run(&"dokku apps:create {slug}")
    setSecretKey(restart = false)


task set_secret_key, "give the app a new Django secret key (logs every user out)":
    requireNoExtraArgs()
    setSecretKey(restart = true)


task add_ssh_key, "allow your public ssh key to push to dokku":
    requireNoExtraArgs()
    # The key is stored under your local user name; dokku refuses a name it already has.
    let keyname = getEnv("USER", getEnv("USERNAME"))
    # Type and key only: the comment behind them could contain quotes.
    let key = readFile(publicKeyPath()).splitWhitespace()[0 .. 1].join(" ")
    run(&"echo '{key}' | dokku ssh-keys:add {keyname}")


task create_and_link_database, &"create a postgres db for {project}":
    requireNoExtraArgs()
    # Same major version as docker-compose.yml, so dumps move both ways.
    run(&"dokku postgres:create {slug}_db --image-version 18")
    run(&"dokku postgres:link {slug}_db {slug}")


task create_and_link_statics, "create and mount the storage directories, serve media and static with nginx":
    requireNoExtraArgs()
    run(&"mkdir -p {remote_static_dir}")
    run(&"mkdir -p {remote_media_dir}")
    run(&"mkdir -p {remote_backup_dir}")
    run(&"mkdir -p {remote_docs_dir}")
    run(&"dokku storage:mount {slug} {remote_static_dir}:/var/www/static")
    run(&"dokku storage:mount {slug} {remote_media_dir}:/var/www/media")
    # the editor guide; not below media, which nginx serves to everyone
    run(&"dokku storage:mount {slug} {remote_docs_dir}:/var/www/docs")
    let config_lines = (&"# Nginx configuration for {slug}\n{media_path()}").splitLines()
    let config_args = config_lines.mapIt("'" & it & "'").join(" ")
    let remote_config_dir = &"/home/dokku/{slug}/nginx.conf.d"
    run(&"mkdir -p {remote_config_dir}")
    run(&"printf '%s\\n' {config_args} > {remote_config_dir}/media_static.conf")
    echo "Nginx config file created on the server"
    # Upload limit for the admin and filer. Written to the app's nginx config with the next deploy.
    run(&"dokku nginx:set {slug} client-max-body-size '50m'")
    run(&"dokku nginx:reload")


task create_domain, "":
    requireNoExtraArgs()
    run(&"dokku domains:clear {slug}")
    let hoststring = domains.join(" ")
    run(&"dokku domains:set {slug} {hoststring}")


task configure_letsencrypt, "":
    requireNoExtraArgs()
    run(&"dokku letsencrypt:set {slug} email {email}")
    run(&"dokku letsencrypt:enable {slug}")
    run(&"dokku letsencrypt:cron-job --add")
    #run(&"dokku redirect:set {slug} {domain}")


## ---------------------------------------------------------------- deploy

task deploy, "push the environment's branch to its dokku app":
    requireNoExtraArgs()
    # Too little disk or memory is a common reason for a failed build.
    showStatus(brief = true)
    run(&"dokku checks:enable {slug}")
    # run(&"dokku checks:disable {slug}")
    echo &"** deploying branch '{branch}' to {envName} **"
    try:
        local(&"git push {repo} {branch}:main")
    except OSError:
        showStatus()
        quit(&"The deploy to {envName} failed, see the output of git push above.", 1)
    showStatus()


task localinit, "add the git remote for the selected environment":
    requireNoExtraArgs()
    let remote = if envName == "live": "dokku" else: &"dokku-{envName}"
    try:
        local(&"git remote add {remote} {repo}")
    except:
        echo &"Could not add remote {remote}, maybe it is already set up?"


## ---------------------------------------------------------------- docs

proc buildDocs() =
    local("uv run --group docs sphinx-build -M html docs/source docs/build")


task build_docs, "build the editor guide into docs/build/html":
    requireNoExtraArgs()
    buildDocs()


task docs_live, "preview the editor guide on http://localhost:8001, rebuilt on every change":
    requireNoExtraArgs()
    local("uv run --group docs sphinx-autobuild docs/source docs/build/html --port 8001")


task deploy_docs, "build the editor guide and upload it to the server (/admin/docs/)":
    requireNoExtraArgs()
    buildDocs()
    run(&"mkdir -p {remote_docs_dir}")
    # --delete removes pages that are no longer part of the build
    local(&"rsync -a --delete ./docs/build/html/ {user}@{ip}:{remote_docs_dir}/")


## ---------------------------------------------------------------- styles

task milton_scss, "write MILTON_BREAKPOINTS to web/static/styles/_milton.scss":
    requireNoExtraArgs()
    local("uv run python web/manage.py milton_scss web/static/styles/_milton.scss --settings=settings.local")


## ---------------------------------------------------------------- remote admin

task manage, "run a manage.py command: nim manage robot.nims [env] \"<command>\"":
    run(&"dokku run {slug} python manage.py {cmmd}")


task logs_web, "":
    requireNoExtraArgs()
    run(&"dokku logs {slug}")


task create_remote_superuser, "create a superuser admin in the remote environment":
    requireNoExtraArgs()
    run(&"dokku run {slug} python manage.py createsuperuser")


task freeze, "list the python packages installed in the remote environment":
    requireNoExtraArgs()
    run(&"dokku run {slug} pip freeze")


task prune, "remove old containers and unused images on the server":
    requireNoExtraArgs()
    run(&"dokku cleanup")
    run(&"docker image prune -a")
    showStatus(brief = true)


## ---------------------------------------------------------------- data

task create_remote_backup, "export the remote database on the server":
    requireNoExtraArgs()
    run(&"mkdir -p {remote_backup_dir}")
    run(&"dokku postgres:export {slug}_db > {remote_backup_dir}/{slug}_export.dump")


task create_backup, "export the remote database and download it":
    requireNoExtraArgs()
    run(&"mkdir -p {remote_backup_dir}")
    run(&"dokku postgres:export {slug}_db > {remote_backup_dir}/{slug}_export.dump")
    local(&"scp {user}@{ip}:{remote_backup_dir}/{slug}_export.dump ./data/backups/{slug}_{envName}_backup.dump")


proc saveDatabase(connectTo, appSlug, appStorage: string) =
    ## Keeps a dated export on the server, before its database is replaced.
    let stamp = CompileDate & "_" & CompileTime.replace(":", "")
    let dump = &"{appStorage}/backups/{appSlug}_before_{stamp}.dump"
    local(&"{connectTo} \"mkdir -p {appStorage}/backups && dokku postgres:export {appSlug}_db > {dump} && exit\"")
    echo &"The previous database is kept on the server: {dump}"


proc emptyDatabase(connectTo, appSlug: string) =
    ## A deployed app has all its tables already, because every deploy migrates.
    local(&"{connectTo} \"echo 'DROP SCHEMA public CASCADE; CREATE SCHEMA public;' | dokku postgres:connect {appSlug}_db && exit\"")


proc replaceDatabase(connectTo, appSlug, appStorage, dump: string) =
    ## Replaces the database of a deployed app with a dump that is on the server.
    saveDatabase(connectTo, appSlug, appStorage)
    # Stopped, so that no request writes into the half imported database.
    # If a step fails the app stays stopped: it has no complete database.
    local(&"{connectTo} \"dokku ps:stop {appSlug} && exit\"")
    emptyDatabase(connectTo, appSlug)
    local(&"{connectTo} \"dokku postgres:import {appSlug}_db < {dump} && exit\"")
    # The code on this server can be newer than the one the dump comes from.
    local(&"{connectTo} \"dokku run {appSlug} python manage.py migrate --noinput && exit\"")
    local(&"{connectTo} \"dokku run {appSlug} python manage.py cleanup_filer_orphans && exit\"")
    local(&"{connectTo} \"dokku ps:start {appSlug} && exit\"")


task clear_remote_db, "delete all data in the remote database (keeps a dated export)":
    requireNoExtraArgs()
    if not confirm(&"** You are about to DELETE all data in the database of {envName}! **", envName):
        echo("Canceling")
        return
    saveDatabase(connect, slug, storage)
    emptyDatabase(connect, slug)
    echo &"The database is empty. Import a dump, or create the tables: nim manage robot.nims {envName} \"migrate\""


## server -->> local
task pull_media_and_data, "replace the local media and database with the server's":
    requireNoExtraArgs()
    local(&"rsync -v --stats --progress -a  {user}@{ip}:{remote_media_dir}/ ./local/local_media/")
    run(&"mkdir -p {remote_backup_dir}")
    run(&"dokku postgres:export {slug}_db > {remote_backup_dir}/{slug}_export.dump")
    local(&"scp {user}@{ip}:{remote_backup_dir}/{slug}_export.dump ./data/backups")
    local(&"docker compose exec db psql -U postgres -d {slug}_db -c \"DROP SCHEMA public CASCADE; CREATE SCHEMA public;\"")
    # ./data/backups is /backups in the container (docker-compose.yml)
    local(&"docker compose exec db pg_restore -h localhost -cO --if-exists -d {slug}_db -U postgres -w /backups/{slug}_export.dump")
    local("uv run python web/manage.py cleanup_filer_orphans --settings=\"settings.local\"")


## local -->> server
task deploy_media_and_data, "replace the server's media and database with the local ones":
    requireNoExtraArgs()
    if not confirm(&"** You are about to OVERWRITE the media and database of {envName} with your local data! **", envName):
        echo("Canceling upload")
        return
    local(&"rsync -v --stats --progress -a ./local/local_media/ {user}@{ip}:{remote_media_dir}")
    run(&"mkdir -p {remote_backup_dir}")
    local(&"docker compose exec db pg_dump -Fc --no-acl --no-owner -h localhost -U postgres -w {slug}_db -f /backups/exported.dump")
    local(&"scp ./data/backups/exported.dump {user}@{ip}:{remote_backup_dir}/exported.dump")
    echo(&"Replacing the {envName} database...")
    replaceDatabase(connect, slug, storage, &"{remote_backup_dir}/exported.dump")


## server -->> server, e.g.  nim transfer robot.nims dev live
task transfer, "copy media + database from one environment to another":
    if envNames.len != 2 or extraArgs.len > 0 or envNames[0] == envNames[1]:
        quit("usage: nim transfer robot.nims <from> <to>", 1)
    let source = conf[envNames[0]]
    let target = conf[envNames[1]]
    let source_connect: string = &"ssh -t {source.user}@{source.ip}"
    let target_connect: string = &"ssh -t {target.user}@{target.ip}"
    let dump_name: string = &"{source.slug}_export.dump"
    let transfer_media_dir: string = "./data/transfer/media"
    let transfer_dump: string = &"./data/transfer/{dump_name}"

    # --- download media + database dump from the source into ./data/transfer ---
    mkDir(transfer_media_dir)
    local(&"rsync -v --stats --progress -a {source.user}@{source.ip}:{source.storage}/media/ {transfer_media_dir}/")
    local(&"{source_connect} \"mkdir -p {source.storage}/backups && dokku postgres:export {source.slug}_db > {source.storage}/backups/{dump_name} && exit\"")
    local(&"scp {source.user}@{source.ip}:{source.storage}/backups/{dump_name} {transfer_dump}")

    # --- once the download is complete, push to the target ---
    if not confirm(&"** Download from {envNames[0]} complete. You are about to OVERWRITE {envNames[1]} with this data! **", envNames[1]):
        echo(&"Canceling upload to {envNames[1]}")
        return
    local(&"rsync -v --stats --progress -a {transfer_media_dir}/ {target.user}@{target.ip}:{target.storage}/media")
    local(&"{target_connect} \"mkdir -p {target.storage}/backups && exit\"")
    local(&"scp {transfer_dump} {target.user}@{target.ip}:{target.storage}/backups/{dump_name}")
    echo(&"Replacing the {envNames[1]} database...")
    replaceDatabase(target_connect, target.slug, target.storage, &"{target.storage}/backups/{dump_name}")


## ---------------------------------------------------------------- scheduled backups
## Database and media to a storage away from the server, see server/backup.sh.

task install_backups, "install the backup script and its settings file on the server":
    requireNoExtraArgs()
    let script = &"/usr/local/bin/{slug}-backup"
    let settingsFile = &"/etc/{slug}-backup.env"
    run("apt-get -y -qq install restic curl")
    local(&"scp ./server/backup.sh {user}@{ip}:{script}")
    local(&"scp ./server/backup.env.example {user}@{ip}:{settingsFile}.example")
    # A checkout on Windows can have CRLF line endings, which bash refuses.
    run(&"sed -i 's/\\r$//' {script} {settingsFile}.example")
    run(&"chmod 700 {script}")
    # Never overwrite settings that are already filled in.
    run(&"test -f {settingsFile} || install -m 600 {settingsFile}.example {settingsFile}")
    run(&"sed -i 's|^STORAGE=.*|STORAGE={storage}|' {settingsFile}")
    echo &"Next: nim configure_backups robot.nims {envName}"


task configure_backups, "enter the storage address, keys and password of the backups":
    ## The server asks the questions, so no key or password is a part of a
    ## command, of this machine's history or of the project.
    requireNoExtraArgs()
    run(&"{slug}-backup configure {envName}")
    echo &"Next: nim run_backup robot.nims {envName}"


task run_backup, "back up the remote database and media now":
    requireNoExtraArgs()
    run(&"{slug}-backup run")


task schedule_backups, "run the backup every night (after run_backup has worked once)":
    requireNoExtraArgs()
    local(&"scp ./server/backup.cron {user}@{ip}:/etc/cron.d/{slug}-backup")
    run(&"sed -i 's/\\r$//' /etc/cron.d/{slug}-backup")
    run(&"chmod 644 /etc/cron.d/{slug}-backup")


task list_backups, "list the scheduled backups":
    requireNoExtraArgs()
    run(&"{slug}-backup list")


## ---------------------------------------------------------------- local development
## Django runs in your python environment, the database in docker compose.

task start, "start local database":
    local("docker compose stop")
    local("docker compose up db")
    local("docker compose stop")


task database, "start local database":
    local("docker compose stop")
    local("docker compose up db")
    local("docker compose stop")


task stop, "stop local database":
    local("docker compose stop")


task update, "run local migrations":
    local("uv run python web/manage.py migrate --settings=\"settings.local\"")


task create_superuser, "create a superuser admin in the local environment":
    local("uv run python web/manage.py createsuperuser --settings=\"settings.local\"")


task create_local_backup, "":
    local(&"docker compose exec db pg_dump -Fc --no-acl --no-owner -h localhost -U postgres -w {slug}_db -f /backups/exported.dump")


task import_local_backup, "":
    local(&"docker compose exec db pg_restore -h localhost -cO --if-exists -U postgres -d {slug}_db  /backups/exported.dump")


task drop_local_db, "":
    local(&"docker compose exec db psql -U postgres -d {slug}_db -c \"DROP SCHEMA public CASCADE; CREATE SCHEMA public;\"")
{% endraw %}
