#!/usr/bin/env bash
# Run the checks CI runs, printing one pass or fail line per step.
#
#   scripts/check.sh                 every step except docker
#   scripts/check.sh deploy audit    only the named steps
#
# See docs/ci.md for what each step covers. A failing step prints its output,
# and the remaining steps still run.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

PIP_AUDIT_VERSION=2.10.1

DEFAULT_STEPS=(
  lock ruff format types pre-commit django migrations config-reference
  requirements deploy audit frontend pytest
)
ALL_STEPS=("${DEFAULT_STEPS[@]}" docker)

# Deployment warnings that wait for the HTTPS settings in issue 86: HSTS, the
# HTTPS redirect, and secure session and CSRF cookies. Any other warning fails.
PENDING_DEPLOY_WARNINGS='security\.W(004|008|012|016)'

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT

export_runtime_requirements() {
  uv export --quiet --frozen --no-dev --group prod --no-hashes \
    --format requirements.txt "$@"
}

check_pre_commit() {
  # ruff, ruff-format and ty are separate steps. The branch hook guards
  # commits to main; it says nothing about the code.
  SKIP=ruff,ruff-format,ty,no-commit-to-branch \
    uv run pre-commit run --all-files --show-diff-on-failure
}

check_requirements() {
  # The header repeats the export command, so compare without it.
  export_runtime_requirements | grep -v '^#' >"$tmpdir/expected.txt" || return 1
  if ! diff -u <(grep -v '^#' requirements.txt) "$tmpdir/expected.txt"; then
    echo "requirements.txt is out of date. Update it with:"
    echo "uv export --format requirements.txt --no-dev --group prod" \
      "--output-file requirements.txt --no-hashes --frozen"
    return 1
  fi
}

check_deploy() {
  # Throwaway values, only so the production settings load. SECRET_KEY has to
  # pass Django's strength check.
  local report="$tmpdir/deploy.txt"
  DJANGO_SETTINGS_MODULE=config.settings.prod \
    SECRET_KEY=check-only-9f2b7d41c6e84a05b3d8e17f6a2c90d5b4e3f1a87c6d5e2f \
    ALLOWED_HOSTS=example.com \
    DATABASE_URL=sqlite:///db.sqlite3 \
    uv run python manage.py check --deploy --fail-level ERROR >"$report" 2>&1
  local status=$?
  cat "$report"
  [[ $status -eq 0 ]] || return 1
  if grep -E '^[^ ]+: \([a-z_]+\.[A-Z][0-9]+\)' "$report" |
    grep -vE "\($PENDING_DEPLOY_WARNINGS\)"; then
    echo "The deployment warnings above are not expected."
    return 1
  fi
}

check_audit() {
  export_runtime_requirements --no-emit-project \
    --output-file "$tmpdir/runtime.txt" || return 1
  uv tool run "pip-audit==$PIP_AUDIT_VERSION" --requirement "$tmpdir/runtime.txt" \
    --no-deps --disable-pip
}

check_frontend() {
  [[ -d node_modules ]] || npm ci || return 1
  npm run typecheck && npm run build
}

run_step() {
  case "$1" in
    lock) uv lock --check ;;
    ruff) uv run ruff check . ;;
    format) uv run ruff format --check --diff . ;;
    types) uv run ty check ;;
    pre-commit) check_pre_commit ;;
    django) uv run python manage.py check --fail-level WARNING ;;
    migrations) uv run python manage.py makemigrations --check --dry-run ;;
    config-reference) uv run python manage.py generate_config_reference --check ;;
    requirements) check_requirements ;;
    deploy) check_deploy ;;
    audit) check_audit ;;
    frontend) check_frontend ;;
    pytest) uv run pytest -q -n auto ;;
    docker) docker build --tag app:check . && scripts/smoke_test_image.sh app:check ;;
  esac
}

steps=("$@")
[[ ${#steps[@]} -gt 0 ]] || steps=("${DEFAULT_STEPS[@]}")
for step in "${steps[@]}"; do
  if [[ " ${ALL_STEPS[*]} " != *" $step "* ]]; then
    echo "Unknown step: $step. Choose from: ${ALL_STEPS[*]}" >&2
    exit 2
  fi
done

failed=0
for step in "${steps[@]}"; do
  if run_step "$step" >"$tmpdir/step.log" 2>&1; then
    printf '[PASS] %s\n' "$step"
  else
    printf '[FAIL] %s\n' "$step"
    cat "$tmpdir/step.log"
    printf '\n'
    failed=1
  fi
done
exit "$failed"
