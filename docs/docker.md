# Docker image

The `Dockerfile` builds one image for production. It runs as the unprivileged user
`app` (uid and gid 10001), and holds no uv, compiler or Node. Its dependencies come from
`uv.lock` and `package-lock.json`. The [front end](frontend.md) is built, and the static
files collected, during the build.

Each [release](releasing.md) publishes this image for amd64 and arm64.

## Running it

With SQLite and no Redis, everything is in one container and one volume:

```sh
docker build --tag app .
docker run --publish 8000:8000 --volume app-data:/data \
  --env APP_BASE_URL=http://localhost:8000 \
  --env DATABASE_URL=sqlite:///db.sqlite3 \
  app
```

Then open <http://localhost:8000>. For PostgreSQL and Redis, set these instead, and keep
the volume for the secret keys:

```sh
  --env DATABASE_URL=postgres://user:password@host:5432/name \
  --env REDIS_URL=redis://host:6379/0 \
```

[configuration.md](configuration.md) lists every variable. Gunicorn also reads its own
`WEB_CONCURRENCY`, the number of worker processes, which is 1 by default.

To run a management command, use the running container:

```sh
docker exec CONTAINER python manage.py create_setup_link
```

This one prints a link for creating the
[first administrator](accounts.md#the-first-administrator).

To run it with PostgreSQL and Redis in one command, use [Docker Compose](compose.md).

## What happens at startup

Every container starts through `config/entrypoint.py`, which:

1. generates [secret keys](#secret-keys) that are missing;
2. waits up to `DB_WAIT_SECONDS` for PostgreSQL;
3. migrates, then runs the startup hooks. A PostgreSQL advisory lock makes containers
   that start together take turns;
4. replaces itself with the role's command, so `docker stop` reaches it directly.

With SQLite there is no wait and no lock, so do not start two containers on one SQLite
file at the same time.

The lock belongs to a database session. If PostgreSQL is behind PgBouncer, use session
pooling.

The container stops with exit code 1 if the database cannot be opened, and 2 if the
configuration is unusable. The last line of the log says what to fix.

### Roles

The role is the container's command. `web`, the default, runs Gunicorn. Arguments after
it go to Gunicorn, as in `web --workers 3`. `runserver` runs Django's development server,
for the [development stack](compose.md#development). Add other roles to `ROLES` in
`config/entrypoint.py`.

### Startup hooks

`STARTUP_HOOKS` in `config/settings/base.py` lists functions to call after migrating,
such as one that adds default rows. Each is a dotted path to a function without
arguments. They run on every start, so running one again must change nothing. The template
has one, which creates the [first administrator](accounts.md#the-first-administrator).

## The data volume

`/data` holds what the app writes to disk: generated secret keys, and the database file
if you use SQLite. Mount a volume there and [back it up](backup.md). Without one, both are
lost when the container is replaced.

A new named volume belongs to `app` already. If you mount a host folder instead, give it
to that user first: `chown 10001:10001 FOLDER`.

### Secret keys

| Variable | File | If it is lost |
| --- | --- | --- |
| `SECRET_KEY` | `/data/secret_key` | Everyone is logged out, and password reset links stop working |
| `FIELD_ENCRYPTION_KEY` | `/data/field_encryption_key` | Saved [secret settings](runtime-settings.md#secret-settings) cannot be read |

A key is generated only when its variable is empty and its file does not exist. When the
variable is set, the file is ignored.

Without a volume, `SECRET_KEY` is generated again for each new container.
`FIELD_ENCRYPTION_KEY` is then not generated at all, because losing it would lose data.
Set both variables if you run without a volume, or run containers on several servers.

To replace `SECRET_KEY`, delete its file and restart. Do not delete
`field_encryption_key` while secret settings are saved.

## Version

The footer of every page and of the admin shows the version and the commit, such as
`Version 1.2.3 (0ff8ff8)`. The build arguments `APP_VERSION` and `APP_COMMIT` set them.
An image you build yourself without them shows `Version dev`.

## Railway

`railway.json` builds this image and starts the entrypoint. Railway sets `PORT`, which
Gunicorn uses.

- The footer shows `Version dev` with the commit that Railway deployed, because Railway
  builds the image itself.
- Set `APP_BASE_URL` to the service's public address, such as
  `https://NAME.up.railway.app`. See [base-url.md](base-url.md).
- For a new site, set `ADMIN_USERNAME` and `ADMIN_PASSWORD`, and remove the password after
  the first deploy.
- Set `CLIENT_IP_HEADER=X-Real-IP`, so that failed sign-ins and new accounts are limited
  per visitor. See [accounts.md](accounts.md).
- With Railway's PostgreSQL, set `SECRET_KEY` and `FIELD_ENCRYPTION_KEY` as variables.
  No volume is needed.
- With SQLite, attach a volume at `/data`. Railway's volumes belong to root, so also set
  `RAILWAY_RUN_UID=0`, which runs the app as root. See
  [Railway's documentation](https://docs.railway.com/reference/volumes).

## Testing the image

```sh
scripts/check.sh docker
```

This builds the image and runs `scripts/smoke_test_image.sh`, as CI does. It starts the
image on SQLite, replaces the container and checks that the data is still there. Then it
starts two containers at once on PostgreSQL with Redis. It also tests the
[Compose stacks](compose.md#testing-the-stack) and the [backups](backup.md).
