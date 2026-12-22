"""Fixtures for the whole test suite."""

import secrets
from pathlib import Path

import pytest
from django.core.cache import caches
from pytest_django.fixtures import SettingsWrapper

from config.runtime_settings import RUNTIME_SETTINGS

FRONTEND_MANIFEST = (
    Path(__file__).parent / "core" / "tests" / "fixtures" / "frontend_manifest.json"
)


@pytest.fixture(autouse=True)
def recorded_frontend_manifest(settings: SettingsWrapper) -> None:
    """Render pages from a recorded Vite manifest, so tests need no front end build."""
    settings.FRONTEND_MANIFEST_PATH = FRONTEND_MANIFEST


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
