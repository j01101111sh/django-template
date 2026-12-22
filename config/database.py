"""Build the ``DATABASES`` and ``CACHES`` settings from connection URLs.

PostgreSQL and Redis are the documented defaults, but a project may choose SQLite,
skip Redis, or both. The choice is always explicit: nothing falls back to SQLite.
"""

from pathlib import Path
from typing import Any

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

POSTGRES_SCHEMES = frozenset({"postgres", "postgresql"})
SQLITE_SCHEME = "sqlite"
REDIS_SCHEMES = frozenset({"redis", "rediss", "unix"})

DATABASE_CHOICES = (
    "Set DATABASE_URL to postgres://user:password@host:5432/name for PostgreSQL, "
    "or to sqlite:///db.sqlite3 for SQLite."
)

CACHE_TABLE = "database_cache"


def _scheme(url: str) -> str:
    """Return the scheme of ``url``, or an empty string if it has none."""
    scheme, separator, _ = url.partition("://")
    return scheme.lower() if separator else ""


def database_from_url(url: str, *, base_dir: Path) -> dict[str, Any]:
    """Return the ``DATABASES`` entry for ``url``.

    A relative SQLite path is taken from ``base_dir``, the data directory, so every
    process opens the same file whatever directory it was started in.

    Raises:
        ImproperlyConfigured: If ``url`` is neither PostgreSQL nor SQLite, or names
            no database. The message leaves the URL out: it may hold a password.
    """
    scheme = _scheme(url)
    if scheme not in POSTGRES_SCHEMES | {SQLITE_SCHEME}:
        raise ImproperlyConfigured(
            f"DATABASE_URL is not a supported database URL. {DATABASE_CHOICES}",
        )
    try:
        config: dict[str, Any] = {
            **dj_database_url.parse(url, conn_max_age=600, conn_health_checks=True),
        }
    except ValueError:
        raise ImproperlyConfigured(
            f"DATABASE_URL cannot be read. {DATABASE_CHOICES}",
        ) from None
    name = str(config["NAME"])
    # dj_database_url turns a bare sqlite:// into an in-memory database, which would
    # lose its data at every restart. Only an explicit :memory: gets one.
    if not name or (name == ":memory:" and ":memory:" not in url):
        raise ImproperlyConfigured(
            f"DATABASE_URL names no database. {DATABASE_CHOICES}",
        )
    if scheme == SQLITE_SCHEME and name != ":memory:":
        config["NAME"] = str(base_dir / name)
    return config


def cache_from_url(redis_url: str) -> dict[str, Any]:
    """Return the default ``CACHES`` entry: Redis at ``redis_url``, or the database.

    Both are shared between processes, unlike Django's in-memory cache.

    Raises:
        ImproperlyConfigured: If ``redis_url`` is set but is not a Redis URL.
    """
    if not redis_url:
        return {
            "BACKEND": "django.core.cache.backends.db.DatabaseCache",
            "LOCATION": CACHE_TABLE,
        }
    if _scheme(redis_url) not in REDIS_SCHEMES:
        raise ImproperlyConfigured(
            "REDIS_URL is not a Redis URL. Set it to redis://host:6379/0, or leave it "
            "empty to cache in the database.",
        )
    return {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": redis_url,
    }
