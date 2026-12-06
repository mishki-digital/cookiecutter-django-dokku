# {{cookiecutter.project_slug}}

## Getting started

### Setup the Python Environment

In PyCharm open the Settings -> Python -> Interpreter panel, click on
`Add Interpreter` and select `Add Local Interpreter`. Choose either 
a Virtualenv or Conda Python 13 setup. 

When the Python Interpreter is ready open a **new terminal** and
install the required python packages:

```shell
pip install -r requirements/local.txt
```

### Setup Frontend Development Environment

In the root directory run the following command to install all necessary 
node packages.

```shell
npm install
```

## Start the local database

```shell
nim database robot.nims
```

Migrate the database either using the PyCharm `Run manage.py task` Tool
from the Tools Menu or in the terminal using the following command:

```shell
python web/manage.py migrate --settings=settings.local
```


## Create a superuser account

```shell
python web/manage.py createsuperuser --settings=settings.local
```

follow the instructions to create an admin superuser. 


## Run the frontend webpack server

```shell
npm run start
```

## Run Django

Use the PyCharm Django runtime configuration to start Django in debug mode.
Or start Django from the 


## Setup permissions to the online system:

In order to interact with the online system you need to setup your permission on the server.

Do you already have a SSH key?
Try this command first
```shell
cat ~/.ssh/id_rsa.pub
```
if your console displays a long code beginning with ssh-rsa then you already have a key, otherwise run the
following command. Type enter twice, make sure NOT to enter a passphrase.

```shell
ssh-keygen -t rsa
```
Once you have your key, register it with the server:

```shell
nim add_ssh_key robot.nims
```

The task uses `~/.ssh/id_ed25519.pub` if you have one, otherwise `~/.ssh/id_rsa.pub`.

## Deploy code changes to the Server

Have you made changes to the css, html, or python code. Then deploy these changes to the server.

```
nim deploy robot.nims
```

## nim robot commands

The tasks are in `robot.nims`, the servers in `robot.settings.nims`. A task
runs against the `dev` environment unless you name another one:

```shell
nim deploy robot.nims
nim deploy robot.nims live
nim manage robot.nims live "showmigrations"
```

A name that is not an environment stops the task, so a typo never ends up on `dev`.

The Django secret key is not part of the code. `create_dokku_app` creates one
on the server and stores it as the app's `DJANGO_SECRET_KEY` config value;
without it the app does not start. Local development and tests use a fixed,
insecure key from `settings/local.py`.

| Task | What it does |
|---|---|
| `create_dokku_app`, `add_ssh_key`, `create_and_link_database`, `create_and_link_statics`, `create_domain`, `configure_letsencrypt` | Set up a new server, in this order |
| `set_secret_key` | Give the app a new Django secret key; logs every user out |
| `localinit` | Add the git remote of the environment |
| `deploy` | Push the environment's `branch` to its dokku app |
| `manage`, `logs_web`, `create_remote_superuser`, `freeze`, `prune` | Work on the running app |
| `create_backup` | Export the server's database and download it to `data/backups` |
| `pull_media_and_data` | Replace the local media and database with the server's |
| `deploy_media_and_data` | Replace the server's media and database with the local ones; asks for the environment's name |
| `transfer` | Copy media and database from one server to another: `nim transfer robot.nims dev live` |
| `start`, `database`, `stop`, `update`, `create_superuser` | Local database, migrations and admin user |
| `create_local_backup`, `import_local_backup`, `drop_local_db` | Local database dumps |
