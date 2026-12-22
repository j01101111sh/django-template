"""Tests for the readiness checks behind ``/readyz``."""

from collections.abc import Callable
from typing import Never

import pytest
from django.core.cache import caches
from django.core.management import call_command
from django.db import InterfaceError, OperationalError, connection
from django.db.migrations.recorder import MigrationRecorder
from django.test.utils import CaptureQueriesContext
from pytest_django.fixtures import SettingsWrapper

from config.database import CACHE_TABLE, cache_from_url
from core.services import readiness
from core.services.readiness import (
    DATABASE_DOWN_REASON,
    CheckResult,
    check_cache,
    check_database,
    check_migrations,
    run_readiness_checks,
)

LOCAL_MEMORY_CACHE = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
}


def raiser(error: Exception) -> Callable[..., Never]:
    """Return a function that raises ``error`` whatever it is called with."""

    def fail(*args: object, **kwargs: object) -> Never:
        """Raise the error."""
        raise error

    return fail


@pytest.mark.django_db
def test_every_check_passes_on_the_configured_services() -> None:
    """The database and cache the environment selects are ready after ``migrate``."""
    assert run_readiness_checks() == [
        CheckResult("database", ok=True),
        CheckResult("cache", ok=True),
        CheckResult("migrations", ok=True),
    ]


@pytest.mark.parametrize("error", [OperationalError, InterfaceError])
def test_database_failure_is_logged_but_not_disclosed(
    error: type[Exception],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The public reason leaves out the details, which are in the log."""
    monkeypatch.setattr(connection, "cursor", raiser(error("no route to db.internal")))
    assert check_database() == CheckResult(
        "database",
        ok=False,
        reason="database is unreachable",
    )
    assert "db.internal" in caplog.text


def test_cache_that_raises_fails(
    settings: SettingsWrapper,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Any error from the cache client counts, and only the log has its text."""
    settings.CACHES = LOCAL_MEMORY_CACHE
    error = ConnectionError("no route to redis.internal")
    monkeypatch.setattr(caches["default"], "set", raiser(error))
    assert check_cache() == CheckResult(
        "cache",
        ok=False,
        reason="cache is unreachable",
    )
    assert "redis.internal" in caplog.text


def test_cache_that_loses_values_fails(settings: SettingsWrapper) -> None:
    """A cache that accepts a value and drops it is not working."""
    settings.CACHES = {
        "default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"},
    }
    assert check_cache() == CheckResult(
        "cache",
        ok=False,
        reason="cache did not keep a value",
    )


@pytest.mark.django_db
def test_database_cache_is_only_read(settings: SettingsWrapper) -> None:
    """A probe never takes the write lock of a SQLite database."""
    settings.CACHES = {"default": cache_from_url("")}
    call_command("createcachetable", verbosity=0)
    with CaptureQueriesContext(connection) as queries:
        result = check_cache()
    assert result == CheckResult("cache", ok=True)
    assert [query["sql"].split()[0] for query in queries] == ["SELECT"]


@pytest.mark.django_db
def test_missing_cache_table_fails(settings: SettingsWrapper) -> None:
    """A database cache whose table was never created is reported."""
    with connection.cursor() as cursor:
        cursor.execute(f"DROP TABLE IF EXISTS {CACHE_TABLE}")
    settings.CACHES = {"default": cache_from_url("")}
    assert not check_cache().ok


@pytest.mark.django_db
def test_unapplied_migration_fails() -> None:
    """A migration the database has not recorded is counted."""
    MigrationRecorder(connection).record_unapplied("core", "0001_initial")
    assert check_migrations() == CheckResult(
        "migrations",
        ok=False,
        reason="1 not applied",
    )


def test_unreadable_migrations_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    """A database error while reading the migrations fails the check."""
    monkeypatch.setattr(
        readiness,
        "unapplied_migration_count",
        raiser(OperationalError("boom")),
    )
    assert check_migrations() == CheckResult(
        "migrations",
        ok=False,
        reason="migrations are unreadable",
    )


@pytest.mark.parametrize(
    ("caches_setting", "cache_result"),
    [
        (LOCAL_MEMORY_CACHE, CheckResult("cache", ok=True)),
        (
            {"default": cache_from_url("")},
            CheckResult("cache", ok=False, reason=DATABASE_DOWN_REASON),
        ),
    ],
)
def test_database_outage_skips_only_what_needs_it(
    caches_setting: dict[str, object],
    cache_result: CheckResult,
    settings: SettingsWrapper,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cache outside the database is still checked, one inside it is not."""
    settings.CACHES = caches_setting
    monkeypatch.setattr(connection, "cursor", raiser(OperationalError("down")))
    monkeypatch.setattr(readiness, "unapplied_migration_count", pytest.fail)
    assert run_readiness_checks()[1:] == [
        cache_result,
        CheckResult("migrations", ok=False, reason=DATABASE_DOWN_REASON),
    ]
