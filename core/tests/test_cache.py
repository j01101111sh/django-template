"""Tests for the configured cache and the creation of its table."""

import pytest
from django.core.cache import caches
from django.core.management import call_command
from django.db import connection
from pytest_django.fixtures import SettingsWrapper

from config.database import CACHE_TABLE, cache_from_url


@pytest.mark.django_db
def test_configured_cache_stores_values() -> None:
    """The cache the environment selects works without any setup step."""
    cache = caches["default"]
    cache.set("key", {"a": 1})
    assert cache.get("key") == {"a": 1}
    cache.delete("key")
    assert cache.get("key") is None


@pytest.mark.django_db
def test_migrate_creates_the_database_cache_table(settings: SettingsWrapper) -> None:
    """``migrate`` creates the table when it is missing, and can run again."""
    with connection.cursor() as cursor:
        cursor.execute(f"DROP TABLE IF EXISTS {CACHE_TABLE}")
    settings.CACHES = {"default": cache_from_url("")}
    call_command("migrate", verbosity=0)
    call_command("migrate", verbosity=0)
    assert CACHE_TABLE in connection.introspection.table_names()


@pytest.mark.django_db
def test_migrate_creates_no_table_for_redis(settings: SettingsWrapper) -> None:
    """A project on Redis gets no unused table."""
    with connection.cursor() as cursor:
        cursor.execute(f"DROP TABLE IF EXISTS {CACHE_TABLE}")
    settings.CACHES = {"default": cache_from_url("redis://localhost:6379/0")}
    call_command("migrate", verbosity=0)
    assert CACHE_TABLE not in connection.introspection.table_names()
