#!/usr/bin/env bash
# Backs up the database and the media files to a restic repository away from
# this server. Installed as /usr/local/bin/{{ cookiecutter.project_slug }}-backup by
# `nim install_backups robot.nims`; the settings are in
# /etc/{{ cookiecutter.project_slug }}-backup.env.
#
#   configure [environment]   ask for the storage, keys and password, and save them
#   run                       back up now, then remove expired backups
#   list                      show the backups
#   check                     read a part of the backups to verify them
#   restore <dir> [snapshot]  unpack a backup (default: the latest) into <dir>
set -euo pipefail

SLUG="{{ cookiecutter.project_slug }}"
ENV_FILE="${BACKUP_ENV_FILE:-/etc/$SLUG-backup.env}"

# ------------------------------------------------------------------ configure
# Asks for the settings, tries them out and only then writes them to $ENV_FILE.

SETTINGS="RESTIC_REPOSITORY RESTIC_PASSWORD AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_DEFAULT_REGION HEALTHCHECK_URL"

give_up() {
  echo >&2
  echo "$1" >&2
  echo "Nothing was saved." >&2
  exit 1
}

# ask <variable> <question> [default]. <variable> must not be called "input":
# the function's own variable would hide it.
ask() {
  local input
  read -r -p "$2${3:+ [$3]}: " input || give_up "Canceled."
  input="${input//[[:space:]]/}"
  printf -v "$1" '%s' "${input:-${3:-}}"
}

# ask_secret <variable> <question>: the input is not shown
ask_secret() {
  local input
  read -r -s -p "$2: " input || give_up "Canceled."
  echo
  # Spaces around it come from copying
  input="${input#"${input%%[![:space:]]*}"}"
  input="${input%"${input##*[![:space:]]}"}"
  printf -v "$1" '%s' "$input"
}

ask_repository() {
  local address host_pattern bucket="" folder
  host_pattern='^(https://)?(([a-z0-9.-]+)\.)?(fsn1|nbg1|hel1)\.your-objectstorage\.com(/([^/]+))?/?$'

  if [ -n "$RESTIC_REPOSITORY" ]; then
    echo "Backups go to: $RESTIC_REPOSITORY"
    ask address "Press Enter to keep this, or type a new storage address"
    [ -n "$address" ] || return 0
  else
    echo "Hetzner: the location (fsn1, nbg1 or hel1) or the URL of the bucket."
    echo "Other S3 storage: its https:// address without the bucket."
    echo "Anything else: a complete restic address, e.g. sftp:user@host:/folder"
    ask address "Storage address"
  fi

  AWS_DEFAULT_REGION=""
  case "$address" in
    "") give_up "The storage address is required." ;;
    s3:* | sftp:*)
      RESTIC_REPOSITORY="$address"
      return 0
      ;;
    fsn1 | nbg1 | hel1) address="https://$address.your-objectstorage.com" ;;
  esac
  if [[ "$address" =~ $host_pattern ]]; then
    AWS_DEFAULT_REGION="${BASH_REMATCH[4]}"
    bucket="${BASH_REMATCH[3]:-${BASH_REMATCH[6]}}"
    address="https://$AWS_DEFAULT_REGION.your-objectstorage.com"
  fi
  address="${address%/}"
  [[ "$address" =~ ^https://[A-Za-z0-9.:-]+$ ]] ||
    give_up "Not a storage address: $address"

  ask bucket "Bucket" "$bucket"
  [[ "$bucket" =~ ^[a-z0-9][a-z0-9.-]+[a-z0-9]$ ]] ||
    give_up "Not a bucket name: '$bucket' (small letters, digits, - and . only)"
  # Every project and environment has a folder of its own, which is a complete
  # restic repository. So several can share a bucket and never mix.
  ask folder "Folder in the bucket" "$SLUG/$1"
  [[ "$folder" =~ ^[A-Za-z0-9][A-Za-z0-9._/-]*$ ]] ||
    give_up "Not a folder name: '$folder'"
  RESTIC_REPOSITORY="s3:$address/$bucket/${folder%/}"
}

ask_keys() {
  local key secret
  ask key "Access key" "$AWS_ACCESS_KEY_ID"
  [ -n "$key" ] || give_up "The access key is required."
  if [ "$key" = "$AWS_ACCESS_KEY_ID" ] && [ -n "$AWS_SECRET_ACCESS_KEY" ]; then
    ask_secret secret "Secret key (hidden; Enter keeps the current one)"
    secret="${secret:-$AWS_SECRET_ACCESS_KEY}"
  else
    ask_secret secret "Secret key (hidden)"
  fi
  [ -n "$secret" ] || give_up "The secret key is required."
  AWS_ACCESS_KEY_ID="$key"
  AWS_SECRET_ACCESS_KEY="$secret"
}

ask_password() {
  local password repeated
  PASSWORD_IS_GENERATED=""
  if [ -n "$RESTIC_PASSWORD" ]; then
    ask_secret password "Backup password (hidden; Enter keeps the current one)"
    [ -n "$password" ] || return 0
  else
    ask_secret password "Backup password (hidden; Enter creates a new one)"
    if [ -z "$password" ]; then
      RESTIC_PASSWORD="$(head -c 32 /dev/urandom | base64 | tr -d '\n')"
      PASSWORD_IS_GENERATED=1
      return 0
    fi
  fi
  ask_secret repeated "Repeat the backup password"
  [ "$password" = "$repeated" ] || give_up "The two passwords are different."
  RESTIC_PASSWORD="$password"
}

# Opens the repository with the new settings, or creates it.
try_repository() {
  local output code=0 answer
  echo
  echo "Connecting to $RESTIC_REPOSITORY ..."
  # restic repeats failed requests for many minutes, hence the time limit
  output="$(timeout 30 restic cat config 2>&1)" || code=$?

  if [ "$code" -eq 0 ]; then
    echo "Connected. The backups there can be read with this password."
    return 0
  fi
  if [ "$code" -eq 12 ] || grep -qi "wrong password" <<<"$output"; then
    give_up "There are backups already, and this is not their password."
  fi
  # `restic init` would create a missing bucket, also one with a typing error.
  if grep -qi "bucket does not exist" <<<"$output"; then
    give_up "This bucket does not exist. Create it first, or check its name."
  fi
  if [ "$code" -ne 10 ] && ! grep -qiE "key does not exist|no such file|file does not exist" <<<"$output"; then
    echo "$output" >&2
    give_up "The storage cannot be opened. Check the address, the keys and their permissions."
  fi

  echo "Connected. There are no backups in this place yet."
  if [ -n "$PASSWORD_IS_GENERATED" ]; then
    echo
    echo "New backup password:"
    echo
    echo "    $RESTIC_PASSWORD"
    echo
    echo "Save it in the password manager NOW. Nobody can read the backups without it."
    ask answer "Type saved when it is there"
    [ "$answer" = "saved" ] || give_up "The password was not confirmed."
  else
    ask answer "Start a new backup repository there? Type yes"
    [ "$answer" = "yes" ] || give_up "Canceled."
  fi
  timeout 120 restic init || give_up "The repository cannot be created. Is the key allowed to write?"
}

# Replaces the settings in the file and leaves its other lines alone.
save_settings() {
  local new line key missing=" $SETTINGS "
  new="$(mktemp "$ENV_FILE.XXXXXX")" # readable by its owner only
  while IFS= read -r line || [ -n "$line" ]; do
    key="${line%%=*}"
    if [[ "$line" == *=* && " $SETTINGS " == *" $key "* ]]; then
      printf '%s=%q\n' "$key" "${!key}"
      missing="${missing/ $key / }"
    else
      printf '%s\n' "$line"
    fi
  done <"$ENV_FILE" >"$new"
  for key in $missing; do
    printf '%s=%q\n' "$key" "${!key}" >>"$new"
  done
  mv "$new" "$ENV_FILE"
}

configure() {
  local name url previous
  if [ ! -f "$ENV_FILE" ]; then
    echo "$ENV_FILE is missing. Run nim install_backups first." >&2
    exit 1
  fi
  load_settings
  for name in $SETTINGS; do
    export "$name=${!name:-}"
  done

  echo
  echo "Backup settings of $SLUG${1:+ ($1)}. Ctrl-C stops without saving."
  echo
  previous="$RESTIC_REPOSITORY"
  ask_repository "${1:-live}"
  case "$RESTIC_REPOSITORY" in s3:*) ask_keys ;; esac
  ask_password
  ask url "Monitor URL, e.g. of healthchecks.io (optional, - for none)" "$HEALTHCHECK_URL"
  [ "$url" != "-" ] || url=""
  [[ -z "$url" || "$url" =~ ^https?:// ]] || give_up "Not a URL: $url"
  HEALTHCHECK_URL="$url"

  try_repository
  save_settings
  if [ "$previous" != "$RESTIC_REPOSITORY" ]; then
    # They are about the storage used before.
    rm -f "$STORAGE/backups/scheduled/last-upload" "$STORAGE/backups/scheduled/check-failed"
  fi
  echo
  echo "Saved in $ENV_FILE"
}

load_settings() {
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
}

if [ "${1:-}" = configure ]; then
  configure "${2:-}"
  exit
fi

load_settings

for name in STORAGE RESTIC_REPOSITORY RESTIC_PASSWORD; do
  if [ -z "${!name:-}" ]; then
    echo "$name is not set in $ENV_FILE" >&2
    exit 1
  fi
done

STATE_DIR="$STORAGE/backups/scheduled"

ping_monitor() {
  # A failing monitor must not make the backup fail.
  if [ -n "${HEALTHCHECK_URL:-}" ]; then
    curl -fsS -m 10 --retry 3 -o /dev/null "$HEALTHCHECK_URL$1" || true
  fi
}

# lock <seconds to wait>: one backup or check at a time
lock() {
  mkdir -p "$STATE_DIR"
  chmod 700 "$STATE_DIR"
  exec 9>"$STATE_DIR/.lock"
  if ! flock -w "$1" 9; then
    echo "another backup or check is still running" >&2
    return 1
  fi
}

backup() {
  local dir="$STATE_DIR"
  lock 0 || exit 1
  trap '[ $? -eq 0 ] || ping_monitor /fail' EXIT

  # Create the repository on the first run. Exit code 10 means "does not
  # exist"; older restic versions return 1 for every error, and then `init`
  # refuses to touch a repository that is already there.
  restic cat config >/dev/null 2>&1 || restic init

  # Database first: every file it refers to is then part of the media copy.
  dokku postgres:export "${SLUG}_db" >"$dir/database.dump.tmp"
  if [ "$(head -c 5 "$dir/database.dump.tmp")" != "PGDMP" ]; then
    echo "the database export is not a PostgreSQL dump" >&2
    exit 1
  fi
  mv "$dir/database.dump.tmp" "$dir/database.dump"

  restic backup --tag "$SLUG" "$dir/database.dump" "$STORAGE/media"
  # Only now the backup is in the storage. server/status.sh reads the time.
  touch "$dir/last-upload"

  restic forget --tag "$SLUG" --prune \
    --keep-daily "${KEEP_DAILY:-7}" \
    --keep-weekly "${KEEP_WEEKLY:-5}" \
    --keep-monthly "${KEEP_MONTHLY:-12}"

  ping_monitor ""
  echo "backup of $SLUG finished"
}

check() {
  trap '[ $? -eq 0 ] || ping_monitor /fail' EXIT
  # A long backup is no reason for an alert.
  lock 7200 || exit 1

  # No ping when it is fine: only a backup may say that there was a backup.
  if ! restic check --read-data-subset=5%; then
    touch "$STATE_DIR/check-failed"
    echo "the backups of $SLUG are damaged or cannot be read" >&2
    exit 1
  fi
  rm -f "$STATE_DIR/check-failed"
  echo "check of $SLUG finished"
}

case "${1:-}" in
  run) backup ;;
  list) restic snapshots --tag "$SLUG" ;;
  check) check ;;
  restore)
    if [ -z "${2:-}" ]; then
      echo "usage: $0 restore <dir> [snapshot]" >&2
      exit 1
    fi
    restic restore "${3:-latest}" --tag "$SLUG" --target "$2"
    ;;
  *)
    echo "usage: $0 configure [environment] | run | list | check | restore <dir> [snapshot]" >&2
    exit 1
    ;;
esac
