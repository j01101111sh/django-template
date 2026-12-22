#!/usr/bin/env bash
# Prepare a checkout for development: dependencies, git hooks, database and
# development data. The dev container runs it when it is created. It is safe to run
# again, and keeps existing data. See docs/codespaces.md.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

echo "Installing dependencies..."
uv sync --locked

echo "Installing git hooks..."
# The hooks are downloaded from GitHub. The site works without them.
uv run pre-commit install --install-hooks ||
  echo "Git hooks were not installed. Retry with: uv run pre-commit install --install-hooks" >&2

echo "Migrating the database..."
uv run python manage.py migrate --noinput

echo "Adding development data..."
uv run python manage.py populate_dev_data

echo "Setup complete. Start the site with: scripts/dev.sh"
