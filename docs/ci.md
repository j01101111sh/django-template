# Continuous integration

`.github/workflows/ci.yml` checks every pull request and runs again on every push
to `main`. A newer push to a pull request cancels its older run; runs on `main`
always finish.

## Jobs

| Check | What it runs | Require it? |
| --- | --- | --- |
| `ruff` | `ruff check` and `ruff format --check` on the whole repository | yes |
| `types` | the strict type check | yes |
| `docs` | builds the [documentation site](docs-site.md), and fails on broken links | yes |
| `frontend` | type-checks the TypeScript, then builds the front end | yes |
| `pytest (postgres)` | Django's system, migration and configuration reference checks, `collectstatic` with the production settings, then the [tests](testing.md) with their coverage minimums, on PostgreSQL with Redis | yes |
| `pytest (sqlite)` | the same on SQLite without Redis | yes |
| `pre-commit` | every other pre-commit hook on all files | yes |
| `docker` | builds the image and [starts it](docker.md#testing-the-image) on SQLite, and on PostgreSQL with Redis; starts each [Compose stack](compose.md); [backs up and restores](backup.md) PostgreSQL | yes |
| `e2e` | builds the image and runs the [browser tests](e2e.md) against it; does nothing when a pull request changes only documentation | yes |
| `security` | `check --deploy` on the production settings, and `pip-audit` on the runtime dependencies | no |

`security` is not required because a newly published advisory would block pull
requests that have nothing to do with it. Look at it when it fails.

The deployment check runs with every HTTPS option on, and any warning fails it. See
[security.md](security.md#checking-a-deployment).

Four more workflows run beside CI. `codeql.yml` reports the `Analyze (python)` and
`CodeQL` checks, which should also be required. `devcontainer.yml` creates the
[dev container](codespaces.md) and starts the site in it. It runs only when the
container's files change, so it must not be required. `publish.yml`
[publishes the image](releasing.md) from `main` and from version tags. On a pull request
that changes the image it only builds and tests both platforms, so it must not be
required either. `docs-pages.yml` [publishes the documentation](docs-site.md#publish-it)
from `main`, once GitHub Pages is on.

## Dependency updates

`.github/dependabot.yml` asks Dependabot for updates once a week. Minor and patch
updates come as one pull request per ecosystem, and each major update as its own. It
covers the Python and npm packages, GitHub Actions, the images in both Dockerfiles and
in the Compose files, dev container features and the pre-commit hooks. Security updates
do not wait for the week.

A new Python or Node image fails the tests on purpose, because every place that names
the version has to change together: `.python-version` or `.nvmrc`, and both Dockerfiles.
Replace that pull request with one that changes them all.

`uv.lock` is the only list of Python versions. For a tool that needs a
`requirements.txt`, export one instead of committing it:

```sh
uv export --no-dev --group prod --output-file requirements.txt
```

## Required checks

A repository admin sets these under **Settings → Rules → Rulesets**, in the
ruleset for `main`. A check can be picked once it has run.

A check's name is its job's `name`. If you rename a job, update the ruleset at the
same time: a required check that never reports blocks every merge.

## Running the checks locally

```sh
scripts/check.sh
```

This prints one `[PASS]` or `[FAIL]` line per step, with the output of any step that
fails, and exits with an error if any did. The `pre-commit` step can fix files in
place, as it does on commit, and `audit` needs network access.

Name steps to run only those:

```sh
scripts/check.sh ruff format types
```

| Step | CI job |
| --- | --- |
| `lock` | every job that installs dependencies |
| `ruff`, `format` | `ruff` |
| `types` | `types` |
| `pre-commit` | `pre-commit` |
| `docs` | `docs` |
| `frontend` | `frontend`; needs Node, and installs the packages if `node_modules/` is missing |
| `django`, `migrations`, `config-reference`, `pytest` | `pytest (postgres)` and `pytest (sqlite)` |
| `deploy`, `audit` | `security` |
| `docker` | `docker`; runs only when named |
| `e2e` | `e2e`; runs only when named, and needs [a browser](e2e.md#run-them) |

The Django and test steps use the database and cache your environment or `.env`
configures, and fail when no database is set. To run the tests the way each CI job
does, with a PostgreSQL user who may create databases:

```sh
DATABASE_URL=postgres://user:password@localhost:5432/name \
  REDIS_URL=redis://localhost:6379/0 scripts/check.sh pytest
DATABASE_URL=sqlite:///db.sqlite3 REDIS_URL= scripts/check.sh pytest
```
