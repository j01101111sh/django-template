# Project guide

A Django project template with accounts, announcements, runtime settings, health checks, a
front end build and a Docker image. Projects start from it, so keep it general.

## Stack and layout

- Python 3.14 or later, Django 6.1, WhiteNoise, Vite, TypeScript, Tailwind and htmx 4.
  Python packages are managed with `uv`.
- PostgreSQL and Redis are the defaults, but a project may choose SQLite or skip Redis.
  Code must work with both. See `docs/database-and-cache.md`.
- Apps are at the repository root: `core` (shared parts), `accounts`,
  `notifications` and `blog` (announcements). Settings and startup code are in `config/`.
- Apps use packages (`models/`, `views/`, `forms/`, `services/`, `tests/`) with one module
  per model, view, form or service.
- Never put the product name in a package, module or app name. It comes from the
  `SITE_NAME` setting only.
- Node is needed only to build: `frontend/src/` becomes `static/dist/`.
- There is no task queue, worker or scheduler. Work is done by the request that causes it.
  See ADR 0006.

## Commands

| Command | Use |
| --- | --- |
| `./dev_setup.sh` | install everything, migrate and add development data |
| `scripts/dev.sh` | run the site and the front end watcher |
| `scripts/check.sh` | every check CI runs, except `docker` and `e2e`; run it before pushing |
| `scripts/check.sh ruff format types` | only the named steps, listed in `docs/ci.md` |
| `uv run pytest -q --tb=short --no-cov <path>` | some of the tests; a full run enforces coverage minimums |
| `uv add <package>` | add a dependency; justify it in the pull request |

The Django and test steps need `DATABASE_URL`, from the environment or `.env`.

If a check fails for a reason outside your change, say so in the pull request. Do not
invent a workaround.

## Conventions

- Use class-based views. Business logic and permission checks go in `services/`, not in
  views or templates.
- Typing is strict, with every `ty` rule an error. A suppression names its rule and gives a
  reason on the same line: `# ty: ignore[rule]  # reason` or `# noqa: CODE  # reason`.
- Every function and method has a docstring, tests included. Comment only logic that is
  not obvious.
- Log with `logging.getLogger(__name__)`, never `print`, and never log keys, tokens or
  passwords.
- Use `secrets`, never `random`, for tokens and other unguessable values.
- Read settings only through the typed `env` helper in `config/env.py`. For a new one, add
  it to `.env.example` and run `uv run python manage.py generate_config_reference`.
- Settings that staff change without a restart are runtime settings. See
  `docs/runtime-settings.md`.
- Store datetimes as aware UTC.
- Startup code must be safe to run again.
- A new page in `docs/` also goes in a list in `docs/index.md`, or the docs build fails.
- Never commit secrets.

## Workflow

- Every pull request meets `docs/definition-of-done.md` and closes one issue, with no
  unrelated refactors.
- Read `docs/adr/README.md` before designing. An accepted record is not edited; a new one
  supersedes it.
- Never commit to `main`, and never merge or enable auto-merge. The maintainer merges.
- Use the `pr-workflow` skill when you start an issue, create a branch or open a pull
  request.
