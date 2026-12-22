#!/bin/sh
# Back up PostgreSQL and /data (the secret keys) to /backups, and restore them. The
# `backup` service in compose.yaml runs this. See docs/backup.md.
#
#   loop            back up now, then every BACKUP_INTERVAL seconds
#   once            back up once
#   list            print the names of the saved backups, oldest first
#   restore [NAME]  replace the database and /data with a backup, the newest by default
#
# A backup is a folder named after its UTC time, with database.dump and data.tar.gz. It
# gets that name only when it is complete. The newest BACKUP_KEEP are kept.
set -eu
umask 077

backups=${BACKUP_ROOT:-/backups}
data=${BACKUP_DATA:-/data}
keep=${BACKUP_KEEP:-7}
interval=${BACKUP_INTERVAL:-86400}
pattern='^[0-9]{8}T[0-9]{6}Z$'

log() { echo "backup: $*"; }
die() {
  log "error: $*" >&2
  exit 1
}

case $keep in '' | *[!0-9]* | 0) die "BACKUP_KEEP must be a whole number, 1 or more" ;; esac
case $interval in '' | *[!0-9]* | 0) die "BACKUP_INTERVAL must be a whole number of seconds" ;; esac

names() { find "$backups" -mindepth 1 -maxdepth 1 -type d -exec basename {} \; | grep -E "$pattern" | sort || true; }

# Every step is joined with && because `set -e` is off in a function whose result is
# tested, as `loop` does.
take() {
  name=$(date -u +%Y%m%dT%H%M%SZ)
  partial=$backups/.$name.partial
  if mkdir "$partial" &&
    pg_dump --format=custom --no-owner --file="$partial/database.dump" &&
    tar -czf "$partial/data.tar.gz" -C "$data" . &&
    mv "$partial" "$backups/$name"; then
    log "saved $name"
    remove_old
  else
    rm -rf "$partial"
    log "error: the backup failed" >&2
    return 1
  fi
}

remove_old() {
  excess=$(($(names | wc -l) - keep))
  [ "$excess" -gt 0 ] || return 0
  names | head -n "$excess" | while read -r old; do
    rm -rf "${backups:?}/$old"
    log "removed $old"
  done
}

restore() {
  name=${1:-$(names | tail -n 1)}
  [ -n "$name" ] || die "there are no backups"
  echo "$name" | grep -qE "$pattern" || die "not the name of a backup: $name"
  source=$backups/$name
  [ -f "$source/database.dump" ] && [ -f "$source/data.tar.gz" ] ||
    die "$name is missing or incomplete"

  # Read both files to the end before anything is replaced.
  sql=$(mktemp)
  trap 'rm -f "$sql"' EXIT
  pg_restore --no-owner --file="$sql" "$source/database.dump" ||
    die "the database in $name is damaged"
  tar -tzf "$source/data.tar.gz" >/dev/null || die "the files in $name are damaged"

  log "restoring $name"
  # One transaction, so a failure leaves the database as it was.
  psql --quiet --output=/dev/null --set=ON_ERROR_STOP=1 --single-transaction \
    --command='DROP SCHEMA public CASCADE' \
    --command='CREATE SCHEMA public AUTHORIZATION pg_database_owner' \
    --command='GRANT USAGE ON SCHEMA public TO PUBLIC' \
    --file="$sql"
  find "$data" -mindepth 1 -delete
  # As root, tar also restores each file's owner.
  tar -xzpf "$source/data.tar.gz" -C "$data"
  log "restored $name"
}

case ${1:-loop} in
  loop)
    trap 'exit 0' TERM INT
    log "every $interval seconds, keeping the newest $keep"
    while true; do
      take || true
      sleep "$interval" &
      wait $!
    done
    ;;
  once) take ;;
  list) names ;;
  restore) restore "${2:-}" ;;
  *) die "unknown command: $1. Use loop, once, list or restore" ;;
esac
