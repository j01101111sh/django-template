#!/usr/bin/env bash
# Prepare a checkout for development: dependencies, front end, git hooks, database
# and development data. The dev container runs it when it is created. It is safe to
# run again, and keeps existing data. See docs/codespaces.md.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "Installing dependencies..."
uv sync --locked

echo "Installing and building the front end..."
if ! command -v npm >/dev/null; then
  echo "npm was not found. Install the Node version in .nvmrc, then run this again." >&2
  exit 1
fi
npm ci --no-audit --no-fund
npm run build

echo "Installing git hooks..."
# The hooks are downloaded from GitHub. The site works without them.
uv run pre-commit install --install-hooks ||
  echo "Git hooks were not installed. Retry with: uv run pre-commit install --install-hooks" >&2

echo "Migrating the database..."
uv run python manage.py migrate --noinput

echo "Adding development data..."
uv run python manage.py populate_dev_data

echo "Setup complete. Start the site with: scripts/dev.sh"
