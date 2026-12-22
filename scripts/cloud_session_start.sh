#!/usr/bin/env bash
# Prepare a Claude Code cloud session: settings, services and dependencies. Claude Code
# runs it when a session starts or resumes (.claude/settings.json). It does nothing
# elsewhere, and is safe to run again. See docs/claude-code.md.
#
# Claude reads what this prints. A step that fails is reported and the rest still run, so
# a session always starts.
set -uo pipefail

[[ "${CLAUDE_CODE_REMOTE:-}" == "true" ]] || exit 0
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

log="$(mktemp)"
trap 'rm -f "$log"' EXIT

# step NAME COMMAND...: run a command, and show its output only if it fails.
step() {
  local name="$1"
  shift
  if "$@" >"$log" 2>&1; then
    echo "Cloud setup: $name: ready"
  else
    echo "Cloud setup: $name: FAILED"
    tail -n 15 "$log"
  fi
}

# setting NAME: the value from the environment or, if that is not set, from .env.
setting() {
  if [[ -n "${!1+set}" ]]; then
    printf '%s' "${!1}"
  else
    sed -n "s/^$1=//p" .env 2>/dev/null | tail -n 1
  fi
}

start_postgres() {
  local user="$1" password="$2" name="$3"
  service postgresql start || return 1
  # psql quotes the values itself. \gexec runs the statement that a query returns, so
  # nothing happens when the role or database exists.
  runuser -u postgres -- psql --quiet --set ON_ERROR_STOP=1 \
    --set user="$user" --set password="$password" --set name="$name" <<'SQL'
SELECT format('CREATE ROLE %I', :'user')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = :'user') \gexec
ALTER ROLE :"user" LOGIN CREATEDB PASSWORD :'password';
SELECT format('CREATE DATABASE %I OWNER %I', :'name', :'user')
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = :'name') \gexec
SQL
}

# Whether a final release, not a beta, of the project's Python is installed.
has_python() {
  local python
  python="$(uv python find --system --no-python-downloads 2>/dev/null)" &&
    "$python" -c 'import sys; sys.exit(sys.version_info.releaselevel != "final")'
}

# The clone has no .env. The example names the project's default database and cache, so a
# project that changes them there changes them here too.
[[ -e .env ]] || step ".env, copied from .env.example" cp .env.example .env

# Start only the services that the settings place on this machine.
local_postgres='^postgres(ql)?://([^:/@]+):([^@]*)@(localhost|127\.0\.0\.1)(:5432)?/([^?]+)'
if [[ "$(setting DATABASE_URL)" =~ $local_postgres ]]; then
  step "PostgreSQL" start_postgres \
    "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}" "${BASH_REMATCH[6]}"
fi
if [[ "$(setting REDIS_URL)" =~ ^redis://(localhost|127\.0\.0\.1)(:6379)?(/|$) ]]; then
  step "Redis" service redis-server start
fi

# The uv on the cloud machine can be too old to know the final release, and would install a
# beta that some packages do not work with. A newer uv fetches it; the old one then uses it.
has_python || step "Python" uv tool run uv@latest python install
step "Python packages" uv sync --locked
# npm writes this file last, so an older or missing one means the packages are out of date.
if [[ package-lock.json -nt node_modules/.package-lock.json ]]; then
  step "front end packages" npm ci --no-audit --no-fund
fi

echo "Cloud setup: to run the site as well, run ./dev_setup.sh first."
