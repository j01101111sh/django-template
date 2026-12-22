# Database and cache

The defaults are PostgreSQL and Redis. Each can be swapped with an environment
variable, and no code changes.

| | Default | Alternative |
| --- | --- | --- |
| Database | `DATABASE_URL=postgres://user:password@host:5432/name` | `DATABASE_URL=sqlite:///db.sqlite3` |
| Cache | `REDIS_URL=redis://host:6379/0` | `REDIS_URL=` (a database table) |

The same variables work in development, tests and production. The database is always
an explicit choice: with none set, or with any other kind of URL, the app stops at
startup and shows both options.

The dev container runs PostgreSQL and Redis.
[Dev container and Codespaces](codespaces.md#use-sqlite-or-go-without-redis) shows how
to remove either.
[Docker Compose](compose.md#without-postgresql-or-redis) does the same for hosting.

## Choosing a database

**PostgreSQL** suits anything with several web processes, background workers or more
than one server. The `PG*` variables (`PGDATABASE`, `PGUSER`, `PGPASSWORD`, `PGHOST`
and `PGPORT`) work in place of `DATABASE_URL`, which wins when both are set.

**SQLite** suits a small site on one server, a prototype, or development without a
database server. Know its limits first:

- Only one process can write at a time. Others wait, and fail with "database is
  locked" after five seconds. Long transactions and busy workers make that likely.
- A transaction that reads and then writes can fail at once, without waiting, if
  another process wrote in between.
- The database is one file, so it must be on a persistent disk that every process
  can reach. Do not put it on a network drive, and do not run more than one server.
  A host that discards the container's files on deploy also discards the database.

A relative path such as `sqlite:///db.sqlite3` starts at `DATA_DIR`: the project folder,
or `/data` in the Docker image, where a [volume](docker.md#the-data-volume) keeps it. An
absolute path has four slashes: `sqlite:////srv/db.sqlite3`.

## Choosing a cache

**Redis** is faster and keeps cache traffic away from the database.

**The database cache** is used when `REDIS_URL` is empty. It is one service fewer to
run, and is still shared between processes. Every cache read and write is a query, so
with SQLite each cache write also takes the single write lock.

`migrate` creates the cache table when the database cache is in use. If you stop using
Redis on a running site, run `migrate` again, which the Docker image does on
every start.

## Writing code that works with both

- Use the Django ORM and `django.core.cache`. Avoid `django.contrib.postgres`, raw SQL
  for one database, and the Redis client itself.
- `select_for_update()` does nothing on SQLite.
- CI runs the tests on PostgreSQL with Redis, and on SQLite without Redis.

In tests every test gets its own cache keys. Do not call `cache.clear()`: on Redis it
empties the whole database, not only the test's keys.

The reasons are in [decision record 0005](adr/0005-configurable-database-and-cache.md). A
project that has settled on PostgreSQL can drop these rules and the SQLite CI job.
