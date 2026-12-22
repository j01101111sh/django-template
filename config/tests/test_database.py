"""Tests for the database and cache choices."""

from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.database import cache_from_url, database_from_url

BASE_DIR = Path("/srv/app")


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_postgres_url(scheme: str) -> None:
    """A PostgreSQL URL gives the PostgreSQL backend and its parts."""
    config = database_from_url(f"{scheme}://me:pw@db:5433/name", base_dir=BASE_DIR)
    assert config["ENGINE"] == "django.db.backends.postgresql"
    assert (config["NAME"], config["USER"], config["PASSWORD"]) == ("name", "me", "pw")
    assert (config["HOST"], config["PORT"]) == ("db", 5433)


@pytest.mark.parametrize(
    ("url", "name"),
    [
        ("sqlite:///db.sqlite3", "/srv/app/db.sqlite3"),
        ("sqlite:////data/db.sqlite3", "/data/db.sqlite3"),
        ("sqlite://:memory:", ":memory:"),
    ],
)
def test_sqlite_url(url: str, name: str) -> None:
    """Relative paths start at the project folder; others are used as given."""
    config = database_from_url(url, base_dir=BASE_DIR)
    assert config["ENGINE"] == "django.db.backends.sqlite3"
    assert config["NAME"] == name


@pytest.mark.parametrize(
    "url",
    [
        "mysql://me:hunter2@db/name",
        "me:hunter2@db/name",
        "postgres://me:hunter2@db",
        "postgres://me:hunter2@db:port/name",
        "sqlite://",
        "sqlite:///",
    ],
)
def test_unusable_url_shows_both_options_and_no_password(url: str) -> None:
    """The error explains both choices without repeating the URL."""
    with pytest.raises(ImproperlyConfigured) as caught:
        database_from_url(url, base_dir=BASE_DIR)
    message = str(caught.value)
    assert "postgres://" in message
    assert "sqlite:///" in message
    assert "hunter2" not in message


@pytest.mark.parametrize("url", ["redis://r:6379/0", "rediss://r:6379/0"])
def test_redis_url_selects_redis(url: str) -> None:
    """A Redis URL makes Redis the cache."""
    assert cache_from_url(url) == {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": url,
    }


def test_no_redis_url_selects_the_database_cache() -> None:
    """Without Redis the cache is still shared between processes."""
    assert cache_from_url("")["BACKEND"].endswith("db.DatabaseCache")


def test_other_cache_url_is_rejected() -> None:
    """A URL for something else stops startup without repeating the URL."""
    with pytest.raises(ImproperlyConfigured, match="REDIS_URL") as caught:
        cache_from_url("memcached://:hunter2@host")
    assert "hunter2" not in str(caught.value)
