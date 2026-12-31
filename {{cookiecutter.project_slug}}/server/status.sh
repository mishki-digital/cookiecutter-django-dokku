{% raw %}#!/usr/bin/env bash
# Read-only overview of the server and this app. `nim status robot.nims` sends
# this script to the server; nothing is installed there.
#
#   status.sh <app> <storage> <domain> [brief]
#
# "brief" shows the server's memory, disk and load only. Lines starting with
# "!" need attention. Always exits with 0: a status never makes a deploy fail.

WARNINGS=()
warn() { WARNINGS+=("$*"); }
row() { printf '  %-13s %s\n' "$1" "$2"; }

show_server() {
  local total available swap percent cores load
  echo "Server $(hostname)"

  read -r total available < <(free -m | awk '/^Mem:/ { print $2, $7 }')
  swap=$(free -m | awk '/^Swap:/ { print $3 " of " $2 " MB used" }')
  row Memory "$available of $total MB available, swap $swap"
  if [ $((available * 100 / total)) -lt 10 ]; then
    warn "Only $available MB of memory available: builds may be killed"
  fi

  # Every file system once, also when Docker or the storage has its own disk
  while read -r size free percent mount; do
    row Disk "$mount: $percent used, $free of $size free"
    percent=${percent%\%}
    if [ "$percent" -ge 80 ]; then
      warn "Disk $mount is $percent% full. See what uses it with: docker system df"
    fi
  done < <(df -h --output=size,avail,pcent,target / /var/lib/docker "$STORAGE" 2>/dev/null | tail -n +2 | sort -u)

  cores=$(nproc)
  load=$(cut -d' ' -f1 /proc/loadavg)
  row Load "$load on $cores CPU core(s), $(uptime -p)"
  if awk "BEGIN { exit !($load > 2 * $cores) }"; then
    warn "High load: $load on $cores CPU core(s)"
  fi

  if [ -f /var/run/reboot-required ]; then
    warn "Updates are waiting for a reboot of the server"
  fi
}

show_apps() {
  local apps running stopped app down
  apps=$(dokku --quiet apps:list 2>/dev/null | sort)
  running=$(docker ps --filter status=running --filter label=com.dokku.container-type=deploy \
    --format '{{.Label "com.dokku.app-name"}}' | sort -u)
  stopped=$(comm -23 <(echo "$apps") <(echo "$running") | paste -sd' ')
  row "Dokku apps" "$(comm -12 <(echo "$apps") <(echo "$running") | grep -c .) of $(echo "$apps" | grep -c .) running${stopped:+, not running: $stopped}"

  row Databases "$(docker ps --filter name=dokku.postgres. --format '{{.Names}}' | grep -vc ambassador) PostgreSQL running"
  down=$(docker ps -a --filter status=restarting --format '{{.Names}}' | paste -sd' ')
  if [ -n "$down" ]; then
    warn "Containers that keep restarting: $down"
  fi

  STATS=$(docker stats --no-stream --format '{{.MemPerc}} {{.Name}} {{.MemUsage}}')
  echo "  Most memory"
  echo "$STATS" | sort -rn | head -n 3 | awk '{ printf "    %-40s %s\n", $2, $3 }'
}

show_app() {
  local up service answer cert expires days state age
  echo
  echo "App $APP"

  up=$(docker ps --filter "label=com.dokku.app-name=$APP" --filter label=com.dokku.container-type=deploy \
    --format '{{.Names}}: {{.Status}}' | paste -sd',')
  row Containers "${up:-none}"
  [ -n "$up" ] || warn "$APP is not running"

  service="dokku.postgres.${APP}_db"
  up=$(docker ps --filter "name=^/?$service\$" --format '{{.Image}}, {{.Status}}')
  row Database "${up:-not running}, $(du -sh "/var/lib/dokku/services/postgres/${APP}_db" 2>/dev/null | cut -f1) on disk"
  [ -n "$up" ] || warn "The database $service is not running"

  # A large media folder can take long to count
  row Media "$(timeout 5 du -sh "$STORAGE/media" 2>/dev/null | cut -f1 | grep . || echo 'not counted')"

  cert="/home/dokku/$APP/tls/server.crt"
  if [ -f "$cert" ]; then
    expires=$(date -d "$(openssl x509 -enddate -noout -in "$cert" | cut -d= -f2)" +%s)
    days=$(((expires - $(date +%s)) / 86400))
    row Certificate "valid for $days more days"
    # Renewed automatically 30 days before the end
    [ "$days" -ge 20 ] || warn "The certificate runs out in $days days and was not renewed"
    answer=$(curl -s -o /dev/null -m 15 -w '%{http_code} in %{time_total}s' "https://$DOMAIN/")
  else
    row Certificate none
    warn "No certificate: nim configure_letsencrypt"
    answer=$(curl -s -o /dev/null -m 15 -w '%{http_code} in %{time_total}s' "http://$DOMAIN/")
  fi
  row "$DOMAIN" "$answer"
  case "$answer" in
    2* | 3*) ;;
    000*) warn "$DOMAIN does not answer" ;;
    *) warn "$DOMAIN answers with ${answer%% *}" ;;
  esac

  # Written by server/backup.sh, last-upload only after a successful upload
  state="$STORAGE/backups/scheduled"
  if [ ! -f "${CRON_DIR:-/etc/cron.d}/$APP-backup" ]; then
    row Backup "no scheduled backups"
  elif [ ! -f "$state/last-upload" ]; then
    row Backup "scheduled, no successful upload yet"
    warn "No backup has reached the storage yet: nim run_backup (after an update of the script: nim install_backups first)"
  else
    age=$((($(date +%s) - $(stat -c %Y "$state/last-upload")) / 3600))
    row Backup "last upload $age hours ago"
    [ "$age" -le 30 ] || warn "The last successful backup is $age hours old. See: journalctl -t $APP-backup"
  fi
  if [ -f "$state/check-failed" ]; then
    warn "The last check of the backups failed. See: journalctl -t $APP-backup"
  fi
}

# Checks by Gatus are in the app's access log, under its name.
show_monitoring() {
  local agent log="/var/log/nginx/$APP-access.log" last="" age site="website not checked"
  agent=$(docker ps --format '{{.Image}}' | grep -c beszel-agent)

  if [ -f "$log" ]; then
    # [31/Dec/2026:09:15:00 +0100] -> 31 Dec 2026 09:15:00 +0100
    last=$(tail -n 20000 "$log" | grep -F '"Gatus/' | tail -n 1 |
      sed -E 's|^[^[]*\[([0-9]+)/([A-Za-z]+)/([0-9]+):([^]]+)\].*|\1 \2 \3 \4|')
  fi
  if [ -n "$last" ]; then
    age=$((($(date +%s) - $(date -d "$last" +%s)) / 60))
    site="website last checked $age minutes ago"
  fi
  if [ "$agent" -gt 0 ]; then
    row Monitoring "server watched, $site"
  else
    row Monitoring "server not watched, $site"
    warn "No monitoring agent on this server (skill: monitoring)"
  fi
  if [ -z "$last" ] || [ "$age" -gt 15 ]; then
    warn "The monitoring does not check $DOMAIN (skill: monitoring)"
  fi
}

main() {
  APP="$1" STORAGE="$2" DOMAIN="$3"
  echo
  show_server
  if [ "${4:-}" != brief ]; then
    show_apps
    show_app
    show_monitoring
  fi
  echo
  if [ "${#WARNINGS[@]}" -eq 0 ]; then
    echo "Nothing needs attention."
  else
    printf '! %s\n' "${WARNINGS[@]}"
  fi
  echo
}

# The script itself arrives on stdin, so no command may read from it.
main "$@" </dev/null
exit 0
{% endraw %}
