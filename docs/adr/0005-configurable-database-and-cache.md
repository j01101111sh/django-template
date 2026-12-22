# 0005. Support SQLite and running without Redis

- Status: Accepted
- Date: 2026-12-22
- Issue: #76
- Deciders: `j01101111sh`

## Context

Projects made from this template range from small sites on one server to sites with
several web processes and workers. PostgreSQL and Redis suit the larger ones, but are
two more services to run for the small ones. The template also fell back to SQLite
without saying so when no database was configured.

## Options considered

### Require PostgreSQL and Redis

- Pro: one setup to test, and every feature of both is available.
- Con: a small project has to run two services it may not need.

### Default to PostgreSQL and Redis, and support SQLite and no Redis

- Pro: each project chooses with environment variables, and no code changes.
- Con: shared code can use only what both setups support, and CI tests both.

## Decision

PostgreSQL and Redis are the defaults. A project can choose SQLite, skip Redis, or
both, through `DATABASE_URL` and `REDIS_URL`. The database is always chosen
explicitly. Without Redis, the cache is a database table.

## Consequences

- Template code uses the Django ORM and `django.core.cache` only. It does not need
  features of PostgreSQL or Redis alone.
- Migrations and tests have to pass on both setups, and CI runs both.
- Nothing may assume that cache reads are free, because each one can be a query.
- A project that settles on one setup can supersede this record and drop the other
  CI job.

## Validation

The `pytest (postgres)` CI check runs with Redis and `pytest (sqlite)` without it.
`config/tests/test_settings.py` checks that no environment starts without a database.
