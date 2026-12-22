# Error reporting

Error reporting is off, and nothing leaves the server, unless `SENTRY_DSN` is set to
the DSN of a [Sentry](https://sentry.io) project or a compatible service. Restart the
app after changing it. An invalid DSN logs a warning and leaves reporting off.

Unhandled exceptions and `logger.error` calls are then reported.

## What is sent

- The exception type and message, and the stack trace with its lines of code
- Recent log messages and database queries, without query parameters
- The environment (`production` or `development`) and the versions of installed packages

## What is never sent

- The request: its URL, query string, headers, cookies and body
- The user, the IP address and the host name
- The values of local variables
- Performance traces and session counts

Everything sent goes through the same [redaction](logging.md#redaction) as the logs.
Exception and log messages are free text, so keep personal data out of them.

The scrubbing is in `config/error_reporting.py`. The test suite never reports errors.
