# Health and readiness

Two public endpoints tell a host or container platform whether the app is working.
Both return JSON, are never cached, and accept only `GET` and `HEAD`.

| Endpoint | Question | Checks | Use it for |
| --- | --- | --- | --- |
| `/healthz` | Is the web process up? | Nothing else | Restarting a container |
| `/readyz` | Can it serve visitors? | Database, cache, migrations | Routing traffic, deploys, uptime monitors |

Do not restart containers on `/readyz`. It fails when the database or Redis is down,
and restarting the web container fixes neither.

## Where to set them

- **Docker**: the image's `HEALTHCHECK` already requests `/healthz`, through
  `scripts/healthcheck.py`. It follows `PORT`. A container that runs something other
  than the web server, such as a worker, must turn it off (`--no-healthcheck`, or
  `healthcheck: disable: true` in Compose).
- **Railway**: a failed check restarts the container, so use `/healthz` as the
  [healthcheck path](https://docs.railway.com/deployments/healthchecks). With
  Serverless on, as in this template's `railway.json`, Railway checks only during a
  deploy, so `/readyz` is safe there and also proves the new version is ready.
- **Kubernetes**: `/healthz` for the liveness probe, `/readyz` for the readiness probe.
- **Uptime monitors**: `/readyz`.

Give `/readyz` a timeout of a few seconds in whatever calls it. A database host that
does not answer at all can keep the request waiting.

## What `/readyz` returns

200 when every check passes, otherwise 503 with a reason for each failure:

```json
{
  "status": "unavailable",
  "checks": {
    "database": {"ok": true},
    "cache": {"ok": false, "reason": "cache is unreachable"},
    "migrations": {"ok": true}
  }
}
```

- **database**: runs a query on the configured database, PostgreSQL or SQLite.
- **cache**: writes a value to Redis and reads it back. Without Redis, it only reads
  the cache table, because a write would take SQLite's single write lock.
- **migrations**: fails while any migration is unapplied.

When the database is down, the checks that need it fail without being run.

The reasons are public, so they never contain error messages or host names. The cause
is in the log, as a warning from `core.services.readiness`. Django also logs each 503
as an error, so with Sentry on, an outage is reported there too.

## How they skip the rest of the app

`HealthCheckMiddleware` answers both paths before host validation, HTTPS redirects,
sessions and authentication. Probes therefore work with any host name, such as
`localhost`, and do not depend on `APP_BASE_URL`. Only the exact paths count:
`/healthz/` is an ordinary 404.

Staff see the same checks on the [operations dashboard](operations-dashboard.md).

To add a check, write a function in `core/services/readiness.py` that returns a
`CheckResult`, and call it in `run_readiness_checks`.
