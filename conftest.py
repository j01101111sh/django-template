"""Fixtures for the whole test suite."""

import secrets

import pytest
from django.core.cache import caches

from config.runtime_settings import RUNTIME_SETTINGS


@pytest.fixture(autouse=True)
def isolated_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give each test its own cache keys.

    A Redis cache outlives a test and is shared by parallel workers and the
    developer's own site. Do not call ``cache.clear()``: on Redis it empties the
    whole database, whatever the prefix.
    """
    monkeypatch.setattr(caches["default"], "key_prefix", f"test-{secrets.token_hex(8)}")


@pytest.fixture(autouse=True)
def unset_runtime_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start each test on the defaults, whatever the developer's ``.env`` sets."""
    for key in RUNTIME_SETTINGS:
        monkeypatch.delenv(key, raising=False)
