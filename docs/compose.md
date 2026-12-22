# Docker Compose

`compose.yaml` runs the app on one server with PostgreSQL and Redis. Small override
files change that stack: one for [development](#development), and one each to
[leave out PostgreSQL or Redis](#without-postgresql-or-redis) or to
[run a published image](#run-a-published-image). It needs Docker Compose
2.24.4 or newer.

## Start it

In a checkout of the project:

```sh
docker compose up -d
```

This builds the [image](docker.md) the first time, so it takes a few minutes. Then open
<http://localhost:8000>. To create the administrator, print a link and open it:

```sh
docker compose exec web python manage.py create_setup_link
```

[accounts.md](accounts.md#the-first-administrator) has another way. After that, people need
an [invite](accounts.md#who-can-join) to join, unless you open registration.

Nothing needs to be configured to try it. Before other people use the site, put these in
a `.env` file next to `compose.yaml`:

```sh
# The address people use. See base-url.md
APP_BASE_URL=https://www.example.com
# Letters and digits only, because it becomes part of a URL
POSTGRES_PASSWORD=
```

Choose the password before the first start. PostgreSQL reads it only when it creates the
database. To change it later, first run
`docker compose exec postgres psql -U postgres -c '\password'`.

Every other variable in [configuration.md](configuration.md) can go in `.env` too. The
exceptions are `DATABASE_URL`, `REDIS_URL`, `DATA_DIR` and `PORT`, which `compose.yaml`
sets itself, so a `.env` made for local development does no harm here.

## Services

| Service | Image | Health check |
| --- | --- | --- |
| `web` | built from `Dockerfile`, or a [published image](#run-a-published-image) | [`/healthz`](health.md) |
| `postgres` | `postgres:18` | `pg_isready` |
| `redis` | `redis:8` | `redis-cli ping` |
| `backup` | `postgres:18` | none; runs only with the [`backup` profile](backup.md) |

`web` starts when PostgreSQL and Redis are healthy, then migrates the database. Only
`web` can be reached from outside the stack. Each service keeps at most 30 MB of logs.

These variables are read by Compose, not by the app:

| Variable | Default | Meaning |
| --- | --- | --- |
| `HTTP_PORT` | `8000` | the port on this machine that serves the site |
| `POSTGRES_PASSWORD` | `postgres` | the database password |
| `BACKUP_KEEP`, `BACKUP_INTERVAL`, `BACKUP_PATH` | see [backup.md](backup.md) | settings of the `backup` profile |
| `DEV_POSTGRES_PORT`, `DEV_REDIS_PORT` | `5432`, `6379` | ports on this machine in the development stack |
| `APP_IMAGE` | none | the image to run, with [`compose.image.yaml`](#run-a-published-image) |
| `COMPOSE_FILE` | `compose.yaml` | the files to use, separated by colons |

## Volumes

| Volume | Holds |
| --- | --- |
| `postgres-data` | the database |
| `app-data` | the generated [secret keys](docker.md#secret-keys), and the database with SQLite |
| `redis-data` | the cache, which is safe to lose |
| `backups` | [backups](backup.md), unless `BACKUP_PATH` is a folder |

`docker compose down` keeps the volumes. `docker compose down --volumes` deletes them and
everything in them.

## Without PostgreSQL or Redis

Add the override files you want to `COMPOSE_FILE` in `.env`, after `compose.yaml`:

```sh
# SQLite instead of PostgreSQL
COMPOSE_FILE=compose.yaml:compose.sqlite.yaml
# PostgreSQL, but no Redis
COMPOSE_FILE=compose.yaml:compose.no-redis.yaml
# Neither: one container
COMPOSE_FILE=compose.yaml:compose.sqlite.yaml:compose.no-redis.yaml
```

Then use `docker compose up -d` as usual. On Windows, separate the files with semicolons.
[Database and cache](database-and-cache.md) explains what each choice means. Switching an
existing site from one database to the other does not move its data.

A project that has settled on one setup can edit `compose.yaml` instead, and delete the
override files.

## Run a published image

`compose.image.yaml` runs an image from the registry instead of building one, so the
server needs no build time. Put both lines in `.env`:

```sh
COMPOSE_FILE=compose.yaml:compose.image.yaml
APP_IMAGE=ghcr.io/OWNER/REPOSITORY:1.2.3
```

The server still needs the Compose files and `scripts/backup.sh`, so keep a checkout
there. The files for leaving out PostgreSQL or Redis can follow in `COMPOSE_FILE`.
[releasing.md](releasing.md#tags) lists the tags. For a private image, log in once with
`docker login ghcr.io`.

## Update

Follow [UPGRADING.md](../UPGRADING.md).

## Development

```sh
docker compose -f compose.yaml -f compose.dev.yaml up --build
```

This is an alternative to the [dev container](codespaces.md) for working on the code with
an editor outside Docker. It changes the stack in three ways:

- `web` mounts the checkout and runs Django's development server, which restarts when the
  code changes. `DEBUG` is on.
- `frontend` builds the [front end](frontend.md), then again whenever a source changes.
  On the first start, pages have no styles until it finishes.
- PostgreSQL and Redis can be reached at `localhost`, with the addresses in
  `.env.example`, so `uv run pytest` works on your machine.

Add the development accounts with:

```sh
docker compose -f compose.yaml -f compose.dev.yaml exec web python manage.py populate_dev_data
```

Run it again with `--build` after changing `pyproject.toml` or `uv.lock`. The SQLite and
no-Redis files work here as well, after `compose.dev.yaml`.

This stack uses the same volumes as `docker compose up` in the same folder. To keep them
apart, add `-p dev`. On Linux, the files in `static/dist/` belong to root, so delete them
with `sudo` before you run `npm run build` yourself.

## Testing the stack

```sh
scripts/smoke_test_compose.sh
```

CI runs this. It starts the stack with every combination of files above and opens the
home page. `scripts/check_backup.sh` tests [backups](backup.md).
