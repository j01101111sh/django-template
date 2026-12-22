#!/usr/bin/env bash
# Start the Compose stack in each way docs/compose.md describes, and check that it
# serves pages.
#
#   scripts/smoke_test_compose.sh
#
# Needs Docker and curl. It removes every container and volume it creates.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Port 0 lets Docker choose free ones, so a running stack is not in the way.
export HTTP_PORT=0 DEV_POSTGRES_PORT=0 DEV_REDIS_PORT=0
# The image that `compose build` makes below stands in for a published one.
export APP_IMAGE="compose-smoke-$$-web"
files=()

compose() {
  docker compose --project-name "compose-smoke-$$" --env-file /dev/null \
    "${files[@]/#/--file=}" "$@"
}

cleanup() {
  local status=$?
  [[ ${#files[@]} -gt 0 ]] || return 0
  [[ $status -eq 0 ]] || compose logs --tail 50 || true
  compose --profile backup down --volumes --timeout 5 >/dev/null 2>&1 || true
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

# expect_stack "SERVICES" FILE...: start the stack from the files, check that exactly
# these services run and that the home page loads, then delete the stack.
expect_stack() {
  local services="$1"
  shift
  files=("$@")
  echo "${files[*]}: $services"
  compose up --detach --wait --wait-timeout 180 --quiet-pull
  [[ "$(compose ps --services | sort | xargs)" == "$services" ]] ||
    fail "these services run: $(compose ps --services | sort | xargs)"
  curl --silent --show-error --fail --output /dev/null --max-time 10 \
    --retry 60 --retry-delay 1 --retry-all-errors "http://localhost:$(compose port web 8000 | sed 's/.*://')/"
  compose down --volumes --timeout 5
}

files=(compose.yaml)
compose build
expect_stack "postgres redis web" compose.yaml
expect_stack "postgres redis web" compose.yaml compose.image.yaml
expect_stack "redis web" compose.yaml compose.sqlite.yaml
expect_stack "postgres web" compose.yaml compose.no-redis.yaml
expect_stack "web" compose.yaml compose.sqlite.yaml compose.no-redis.yaml
expect_stack "frontend postgres redis web" compose.yaml compose.dev.yaml

echo "PASS"
