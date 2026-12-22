"""Fixtures and plugins for the whole test suite. See docs/testing.md."""

import secrets
from collections.abc import Generator
from datetime import datetime
from pathlib import Path

import pytest
import time_machine
from django.core.cache import caches
from pytest_django import Settings

from config.runtime_settings import RUNTIME_SETTINGS, RegistrationMode
from core.tests.support.clock import DEFAULT_FROZEN_AT, frozen_clock

pytest_plugins = ["core.tests.support.coverage_gate", "core.tests.support.network"]

FRONTEND_MANIFEST = (
    Path(__file__).parent / "core" / "tests" / "fixtures" / "frontend_manifest.json"
)


@pytest.fixture(autouse=True)
def recorded_frontend_manifest(settings: Settings) -> None:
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


@pytest.fixture
def open_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let anyone sign up. By default people need an invite."""
    monkeypatch.setenv("REGISTRATION_MODE", RegistrationMode.OPEN.value)


@pytest.fixture
def frozen_now() -> Generator[datetime]:
    """Stop the clock at a fixed time and return that time."""
    with frozen_clock():
        yield DEFAULT_FROZEN_AT


@pytest.fixture
def clock() -> Generator[time_machine.Traveller]:
    """Stop the clock, for a test that moves it with ``shift`` or ``move_to``."""
    with frozen_clock() as traveller:
        yield traveller
