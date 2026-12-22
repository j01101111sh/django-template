#!/usr/bin/env bash
# Run every development process in Procfile.dev in one terminal. Ctrl-C stops all.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Honcho would let .env override real environment variables, the opposite of the
# app's own rule. Give it no file, and let the app read .env itself.
exec uv run honcho --env /dev/null --procfile Procfile.dev start
