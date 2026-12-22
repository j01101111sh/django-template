#!/usr/bin/env bash
# Prove that the backup and restore in docs/backup.md work.
#
#   scripts/check_backup.sh
#
# It backs up a throwaway stack, deletes the stack with its volumes, restores into a new
# one and compares. Needs Docker, but not the app's image.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

work="$(mktemp -d)"
# A folder on the host, so the backups outlive the stack.
export BACKUP_PATH="$work/backups" BACKUP_KEEP=2
mkdir "$BACKUP_PATH"

compose() {
  docker compose --project-name "backup-check-$$" --env-file /dev/null \
    --file compose.yaml --profile backup "$@"
}
backup() { compose run --rm backup "$@"; }
# The backups belong to root, so look at them from a container.
in_backup() { compose run --rm --no-deps --entrypoint sh backup -c "$1"; }
sql() { compose exec -T postgres psql -U postgres -d app -v ON_ERROR_STOP=1 -tAc "$1"; }

cleanup() {
  in_backup 'find /backups -mindepth 1 -delete' >/dev/null 2>&1 || true
  compose down --volumes --timeout 5 >/dev/null 2>&1 || true
  rm -rf "$work"
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

# expect WHAT EXPECTED ACTUAL
expect() { [[ "$2" == "$3" ]] || fail "$1: expected '$2', got '$3'"; }

echo "Back up three times, keeping two"
compose up --detach --wait postgres
sql "CREATE TABLE note (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, body text)"
sql "INSERT INTO note (body) VALUES ('first'), ('second')"
in_backup 'echo original-key > /data/secret_key &&
  chmod 600 /data/secret_key && chown 10001:10001 /data/secret_key'
for _ in 1 2 3; do
  backup once
  sleep 1.1 # the names are in whole seconds
done
expect "backups kept" 2 "$(backup list | wc -l)"
newest="$(backup list | tail -n 1)"
expect "mode of the dump" 600 "$(in_backup "stat -c %a /backups/$newest/database.dump")"

echo "Restore into a new stack that holds other data"
compose down --volumes --timeout 5
compose up --detach --wait postgres
sql "CREATE TABLE leftover (id int)"
in_backup 'echo other-key > /data/secret_key && touch /data/leftover'
# Twice, because the second run replaces a schema that a restore made.
for _ in 1 2; do backup restore; done
expect "rows" "1:first 2:second" "$(sql "SELECT string_agg(id || ':' || body, ' ' ORDER BY id) FROM note")"
expect "next id" 3 "$(sql "INSERT INTO note (body) VALUES ('third') RETURNING id" | head -n 1)"
expect "tables" note "$(sql "SELECT string_agg(tablename, ' ') FROM pg_tables WHERE schemaname = 'public'")"
expect "files" "original-key 600 10001" "$(in_backup 'echo $(cat /data/secret_key) $(stat -c "%a %u" /data/secret_key)')"
in_backup '! test -e /data/leftover' || fail "/data still has a file that is not in the backup"

echo "A restore that cannot work changes nothing"
in_backup "mkdir /backups/20000101T000000Z && cp /backups/$newest/data.tar.gz /backups/20000101T000000Z &&
  head -c 500 /backups/$newest/database.dump > /backups/20000101T000000Z/database.dump"
for name in 20000101T000000Z 19990101T000000Z ../etc; do
  ! backup restore "$name" || fail "restoring $name did not fail"
done
expect "rows after failed restores" 3 "$(sql "SELECT count(*) FROM note")"
expect "key after failed restores" original-key "$(in_backup 'cat /data/secret_key')"

echo "PASS"
