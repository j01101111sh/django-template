"""Readiness checks: can this instance serve real requests right now?

Each check returns a result instead of raising, and logs the cause of a failure.
"""

import logging
import secrets
from dataclasses import dataclass

from django.core.cache import caches
from django.core.cache.backends.db import BaseDatabaseCache
from django.db import Error, connection
from django.db.migrations.executor import MigrationExecutor

logger = logging.getLogger(__name__)

CACHE_PROBE_TIMEOUT_SECONDS = 10

DATABASE_DOWN_REASON = "not checked, because the database is unreachable"


@dataclass(frozen=True, slots=True)
class CheckResult:
    """The outcome of one check.

    ``reason`` explains a failure. Anyone can read it at ``/readyz``, so it never
    holds exception text, host names or credentials. Those go to the log.
    """

    name: str
    ok: bool
    reason: str = ""


def check_database() -> CheckResult:
    """Run a trivial query on the default database."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Error:
        logger.warning("Readiness: the database check failed", exc_info=True)
        return CheckResult("database", ok=False, reason="database is unreachable")
    return CheckResult("database", ok=True)


def cache_uses_database() -> bool:
    """Return whether the default cache is a database table."""
    return isinstance(caches["default"], BaseDatabaseCache)


def check_cache() -> CheckResult:
    """Write a value to the default cache and read it back.

    A cache in the database is only read. Writing would take SQLite's single write
    lock on every probe, and fail whenever another process holds it.
    """
    cache = caches["default"]
    # A key of its own, so that simultaneous probes cannot overwrite each other.
    token = secrets.token_hex(8)
    key = f"readyz:{token}"
    try:
        if cache_uses_database():
            cache.get(key)
            return CheckResult("cache", ok=True)
        cache.set(key, token, timeout=CACHE_PROBE_TIMEOUT_SECONDS)
        kept = cache.get(key) == token
    except Exception:  # each backend raises its own errors
        logger.warning("Readiness: the cache check failed", exc_info=True)
        return CheckResult("cache", ok=False, reason="cache is unreachable")
    if not kept:
        logger.warning("Readiness: the cache did not keep a value")
        return CheckResult("cache", ok=False, reason="cache did not keep a value")
    return CheckResult("cache", ok=True)


def unapplied_migration_count() -> int:
    """Return how many migrations the default database still needs."""
    executor = MigrationExecutor(connection)
    return len(executor.migration_plan(executor.loader.graph.leaf_nodes()))


def check_migrations() -> CheckResult:
    """Fail while any migration is unapplied."""
    try:
        count = unapplied_migration_count()
    except Error:
        logger.warning("Readiness: the migration check failed", exc_info=True)
        return CheckResult("migrations", ok=False, reason="migrations are unreadable")
    if count:
        logger.warning("Readiness: %d unapplied migrations", count)
        return CheckResult("migrations", ok=False, reason=f"{count} not applied")
    return CheckResult("migrations", ok=True)


def run_readiness_checks() -> list[CheckResult]:
    """Run every check, always in the same order.

    When the database is down, the checks that need it fail without being run, so
    that they do not each wait for a connection.
    """
    database = check_database()
    if database.ok:
        return [database, check_cache(), check_migrations()]
    skipped = CheckResult("cache", ok=False, reason=DATABASE_DOWN_REASON)
    return [
        database,
        skipped if cache_uses_database() else check_cache(),
        CheckResult("migrations", ok=False, reason=DATABASE_DOWN_REASON),
    ]
