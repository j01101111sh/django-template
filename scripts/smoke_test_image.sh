#!/usr/bin/env bash
# Start a built image the ways docs/docker.md describes, and check that it serves pages.
#
#   scripts/smoke_test_image.sh IMAGE
#
# Needs Docker and curl. It removes every container, volume and network it creates.
set -euo pipefail

image="${1:?Usage: scripts/smoke_test_image.sh IMAGE}"
prefix="smoke-$$"
volume="$prefix-data"
network="$prefix-net"

cleanup() {
  local status=$?
  local containers
  containers="$(docker ps --all --quiet --filter "name=^$prefix-")"
  if [[ -n "$containers" ]]; then
    if [[ $status -ne 0 ]]; then
      for container in $containers; do
        docker logs --tail 50 "$container" 2>&1 || true
      done
    fi
    # shellcheck disable=SC2086  # one argument per container id
    docker rm --force --volumes $containers >/dev/null
  fi
  docker volume rm --force "$volume" >/dev/null
  docker network rm "$network" >/dev/null 2>&1 || true
}
trap cleanup EXIT

fail() {
  echo "FAIL: $*" >&2
  exit 1
}

# start_app NAME [docker run options]: start the web role in the background.
start_app() {
  local name="$prefix-$1"
  shift
  docker run --detach --name "$name" --publish 127.0.0.1::8000 \
    --env APP_BASE_URL=http://localhost "$@" "$image" >/dev/null
}

# base_url NAME: print the address of a container started by start_app.
base_url() {
  echo "http://localhost:$(docker port "$prefix-$1" 8000/tcp | head -n 1 | sed 's/.*://')"
}

# expect_pages NAME: wait for the home page, then check its built stylesheet.
expect_pages() {
  local url page asset
  url="$(base_url "$1")"
  for _ in $(seq 60); do
    if page="$(curl --silent --fail --max-time 5 "$url/")"; then
      asset="$(grep -oE '/static/dist/[^"]+\.css' <<<"$page" | head -n 1)" ||
        fail "$1: the home page links no built stylesheet"
      curl --silent --fail --head "$url$asset" | grep -qi '^cache-control:.*immutable' ||
        fail "$1: $asset is not served with long-lived cache headers"
      return
    fi
    [[ "$(docker inspect --format '{{.State.Running}}' "$prefix-$1")" == true ]] ||
      fail "$1: the container stopped"
    sleep 1
  done
  fail "$1: no page after 60 seconds"
}

# expect_healthy NAME: wait for the image's HEALTHCHECK to pass.
expect_healthy() {
  for _ in $(seq 45); do
    [[ "$(docker inspect --format '{{.State.Health.Status}}' "$prefix-$1")" != healthy ]] ||
      return 0
    sleep 1
  done
  fail "$1: not healthy after 45 seconds"
}

echo "The image is unprivileged and has no build tools"
docker run --rm --entrypoint sh "$image" -c '
  [ "$(id -u)" -ne 0 ] || { echo "runs as root"; exit 1; }
  [ ! -w /code ] || { echo "/code is writable"; exit 1; }
  for tool in uv gcc cc make node npm; do
    ! command -v "$tool" || exit 1
  done' || fail "see above"

echo "SQLite without Redis: the database and keys outlive the container"
sqlite=(--volume "$volume:/data" --env DATABASE_URL=sqlite:///db.sqlite3)
start_app sqlite "${sqlite[@]}"
expect_pages sqlite
expect_healthy sqlite
docker exec "$prefix-sqlite" sh -c 'test -s /data/db.sqlite3 && test -s /data/field_encryption_key' ||
  fail "the database or the encryption key is not in /data"
docker exec "$prefix-sqlite" python manage.py check ||
  fail "a command run with docker exec does not work"
version="$(docker exec "$prefix-sqlite" printenv APP_VERSION)"
page="$(curl --silent --fail "$(base_url sqlite)/")"
grep -qF "Version $version" <<<"$page" ||
  fail "the footer does not show version $version"
key="$(docker exec "$prefix-sqlite" sha256sum /data/secret_key)"
! docker logs "$prefix-sqlite" 2>&1 | grep '"level": "ERROR"' ||
  fail "the log has the errors above"
docker stop "$prefix-sqlite" >/dev/null
code="$(docker inspect --format '{{.State.ExitCode}}' "$prefix-sqlite")"
[[ "$code" == 0 ]] || fail "docker stop ended with exit code $code, not 0"
docker rm "$prefix-sqlite" >/dev/null
start_app sqlite "${sqlite[@]}"
expect_pages sqlite
[[ "$(docker exec "$prefix-sqlite" sha256sum /data/secret_key)" == "$key" ]] ||
  fail "the second container has another secret key"

echo "PostgreSQL and Redis: two containers start before the database does"
docker network create "$network" >/dev/null
postgres=(
  --network "$network" --env SECRET_KEY=smoke-test-only
  --env DATABASE_URL=postgres://postgres:postgres@db:5432/app
  --env REDIS_URL=redis://cache:6379/0
)
start_app web1 "${postgres[@]}"
start_app web2 "${postgres[@]}"
docker run --detach --name "$prefix-cache" --network "$network" \
  --network-alias cache redis:8 >/dev/null
docker run --detach --name "$prefix-db" --network "$network" --network-alias db \
  --env POSTGRES_PASSWORD=postgres --env POSTGRES_DB=app postgres:18 >/dev/null
expect_pages web1
expect_pages web2

echo "PASS"
