# Logging

Everything is logged to the console (stderr), where the host or container platform
collects it. Nothing is written to files.

```python
import logging

logger = logging.getLogger(__name__)
logger.info("Published post %s", post.pk)
```

Pass values as arguments rather than in an f-string. Ruff checks this.

## Format

Development writes text, with the request ID in brackets:

```text
2026-12-22 16:40:11,204 WARNING [b7a0875e3fdf8c21] django.request: Not Found: /x/
```

Production writes one JSON object per line, with `timestamp`, `level`, `logger`,
`request_id` and `message`, then `exception`, `stack` and any plain `extra=` values
when present. `LOG_FORMAT=text` or `LOG_FORMAT=json` overrides either.

## Levels

- `LOG_LEVEL` sets the level for everything. The default is `INFO`.
- `LOG_LEVELS` sets single loggers, and the loggers below them:
  `LOG_LEVELS=blog=DEBUG,django.request=ERROR`.

Two useful ones:

- `django.db.backends=DEBUG` logs SQL in development. Queries can hold personal data.
- `gunicorn.access=INFO` logs every request in production.

An unknown level or format stops the app at startup.

## Request IDs

Each request gets a new ID. It appears on every line logged while the request runs,
and in the `X-Request-ID` response header, so someone can quote it in a bug report.
Lines from outside a request, such as management commands, show `-`.

## Slow requests and server errors

A request that takes at least `SLOW_REQUEST_MS` (default 2000), or that ends in a 5xx
status, logs one line. The query string is left out:

```text
Request GET /blog/ status=200 duration_ms=2412 slow=true
```

## Redaction

Secrets are replaced with `[REDACTED]` in messages, tracebacks, stacks and `extra=`
values, before the line is formatted:

- The value of every environment variable registered with `secret=True`, wherever it
  appears. Values under eight characters are skipped, because masking them would also
  hide ordinary text.
- Values that follow a name containing `token`, `secret`, `password`, `sessionid`,
  `api_key` or similar.
- `Authorization` headers, passwords in URLs, and tokens in password reset, invite and
  setup links.

Code that loads a secret from anywhere else should call
`core.log.redaction.register_secret(value)`.

Redaction is a safety net. Do not log secrets on purpose.
