#!/usr/bin/env bash
# Backs up the database and the media files to a restic repository away from
# this server. Installed as /usr/local/bin/{{ cookiecutter.project_slug }}-backup by
# `nim install_backups robot.nims`; the settings are in
# /etc/{{ cookiecutter.project_slug }}-backup.env.
#
#   run                       back up now, then remove expired backups
#   list                      show the backups
#   check                     read a part of the backups to verify them
#   restore <dir> [snapshot]  unpack a backup (default: the latest) into <dir>
set -euo pipefail

SLUG="{{ cookiecutter.project_slug }}"
ENV_FILE="${BACKUP_ENV_FILE:-/etc/$SLUG-backup.env}"

set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a

for name in STORAGE RESTIC_REPOSITORY RESTIC_PASSWORD; do
  if [ -z "${!name:-}" ]; then
    echo "$name is not set in $ENV_FILE" >&2
    exit 1
  fi
done

ping_monitor() {
  # A failing monitor must not make the backup fail.
  if [ -n "${HEALTHCHECK_URL:-}" ]; then
    curl -fsS -m 10 --retry 3 -o /dev/null "$HEALTHCHECK_URL$1" || true
  fi
}

backup() {
  local dir="$STORAGE/backups/scheduled"
  mkdir -p "$dir"
  chmod 700 "$dir"

  exec 9>"$dir/.lock"
  if ! flock -n 9; then
    echo "another backup is still running" >&2
    exit 1
  fi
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
  restic forget --tag "$SLUG" --prune \
    --keep-daily "${KEEP_DAILY:-7}" \
    --keep-weekly "${KEEP_WEEKLY:-5}" \
    --keep-monthly "${KEEP_MONTHLY:-12}"

  ping_monitor ""
  echo "backup of $SLUG finished"
}

case "${1:-}" in
  run) backup ;;
  list) restic snapshots --tag "$SLUG" ;;
  check) restic check --read-data-subset=5% ;;
  restore)
    if [ -z "${2:-}" ]; then
      echo "usage: $0 restore <dir> [snapshot]" >&2
      exit 1
    fi
    restic restore "${3:-latest}" --tag "$SLUG" --target "$2"
    ;;
  *)
    echo "usage: $0 run | list | check | restore <dir> [snapshot]" >&2
    exit 1
    ;;
esac
