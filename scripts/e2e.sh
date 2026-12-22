#!/usr/bin/env bash
# Run the browser tests in e2e/ against a built image. See docs/e2e.md.
#
#   scripts/e2e.sh IMAGE [pytest arguments]
#
# Needs Docker, curl, and the browser from `uv run playwright install chromium`. It
# removes every container and volume it creates. Screenshots of failed tests, and the log
# of each service, are left in e2e-results/.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

export APP_IMAGE="${1:?Usage: scripts/e2e.sh IMAGE [pytest arguments]}"
shift

results=e2e-results
# Port 0 lets Docker choose a free one, so a running stack is not in the way.
export HTTP_PORT=0 APP_BASE_URL=http://localhost

compose() {
  docker compose --project-name "e2e-$$" --env-file /dev/null \
    --file compose.yaml --file compose.image.yaml "$@"
}

cleanup() {
  mkdir -p "$results"
  for service in web postgres redis; do
    compose logs --no-color --timestamps "$service" >"$results/$service.log" 2>&1 || true
  done
  compose down --volumes --timeout 5 >/dev/null 2>&1 || true
}
trap cleanup EXIT

# Ready means that the image's own health check passes.
compose up --detach --wait --wait-timeout 180 --quiet-pull

E2E_BASE_URL="http://localhost:$(compose port web 8000 | sed 's/.*://')"
E2E_ADMIN_USERNAME=e2e-admin
E2E_ADMIN_PASSWORD="$(uv run python -c 'import secrets; print(secrets.token_urlsafe())')"
export E2E_BASE_URL E2E_ADMIN_USERNAME E2E_ADMIN_PASSWORD
DJANGO_SUPERUSER_PASSWORD="$E2E_ADMIN_PASSWORD" compose exec -T \
  --env DJANGO_SUPERUSER_PASSWORD web python manage.py createsuperuser \
  --noinput --username "$E2E_ADMIN_USERNAME" --email admin@example.com

uv run pytest -c e2e/pytest.ini --rootdir . --output "$results" "$@" e2e
