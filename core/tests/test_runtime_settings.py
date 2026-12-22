"""Tests for finding, saving and caching runtime settings."""

import pytest
from cryptography.fernet import Fernet
from django.core.cache import caches
from django.db import DatabaseError
from pytest_django import DjangoAssertNumQueries, DjangoCaptureOnCommitCallbacks
from pytest_django.fixtures import SettingsWrapper

from config.env import Env
from config.runtime_settings import (
    RUNTIME_SETTINGS,
    RuntimeSetting,
    register_runtime_settings,
)
from core.log.redaction import redact
from core.models import SiteSetting
from core.services import runtime_settings
from core.services.runtime_settings import Source
from core.services.secret_values import SecretValueError

pytestmark = pytest.mark.django_db

SECRET = RuntimeSetting(
    key="TEST_SECRET",
    kind="str",
    default="",
    description="A secret.",
    secret=True,
)
SIZE = RuntimeSetting(key="TEST_SIZE", kind="int", default=5, description="A number.")
COLOR = RuntimeSetting(
    key="TEST_COLOR",
    kind="str",
    default="red",
    choices=("red", "blue"),
    description="A choice.",
)


@pytest.fixture(autouse=True)
def extra_settings(monkeypatch: pytest.MonkeyPatch, settings: SettingsWrapper) -> None:
    """Define one setting of each kind the template has no example of."""
    for setting in (SECRET, SIZE, COLOR):
        monkeypatch.setitem(RUNTIME_SETTINGS, setting.key, setting)
    settings.FIELD_ENCRYPTION_KEY = Fernet.generate_key().decode()


def test_environment_wins_over_database_over_default(
    monkeypatch: pytest.MonkeyPatch,
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    """Each source replaces the one below it, and says so."""
    assert runtime_settings.resolve("SITE_NAME").source is Source.DEFAULT
    with django_capture_on_commit_callbacks(execute=True):
        runtime_settings.save("SITE_NAME", "Saved")
    saved = runtime_settings.resolve("SITE_NAME")
    assert (saved.value, saved.source) == ("Saved", Source.DATABASE)
    monkeypatch.setenv("SITE_NAME", "From env")
    from_env = runtime_settings.resolve("SITE_NAME")
    assert (from_env.value, from_env.source) == ("From env", Source.ENVIRONMENT)
    monkeypatch.setenv("SITE_NAME", " ")
    assert runtime_settings.get_str("SITE_NAME") == "Saved"


def test_change_and_reset_apply_on_the_next_read(
    django_capture_on_commit_callbacks: DjangoCaptureOnCommitCallbacks,
) -> None:
    """Saving and deleting both clear the cached values."""
    assert runtime_settings.get_int("TEST_SIZE") == 5
    with django_capture_on_commit_callbacks(execute=True):
        runtime_settings.save("TEST_SIZE", "7")
    assert runtime_settings.get_int("TEST_SIZE") == 7
    with django_capture_on_commit_callbacks(execute=True):
        SiteSetting.objects.get(key="TEST_SIZE").delete()
    assert runtime_settings.get_int("TEST_SIZE") == 5


def test_saved_values_are_cached(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A second read does not load the rows again."""
    runtime_settings.get_str("SITE_NAME")
    monkeypatch.setattr(SiteSetting, "objects", None)
    assert runtime_settings.get_str("SITE_NAME") == "Django Template"


def test_several_values_take_one_read(
    monkeypatch: pytest.MonkeyPatch,
    django_assert_num_queries: DjangoAssertNumQueries,
) -> None:
    """Without a cache, any number of settings costs a single query."""
    monkeypatch.setattr(caches["default"], "get", lambda key: None)
    monkeypatch.setattr(caches["default"], "set", lambda key, value, timeout: None)
    with django_assert_num_queries(1):
        runtime_settings.resolve_many(RUNTIME_SETTINGS)


@pytest.mark.parametrize(
    ("key", "raw"),
    [
        ("TEST_SIZE", "many"),
        ("TEST_COLOR", "green"),
        ("FEATURE_ANNOUNCEMENTS", "maybe"),
    ],
)
def test_invalid_value_is_not_saved(key: str, raw: str) -> None:
    """The setting's type and choices are checked first."""
    with pytest.raises(ValueError, match="expected"):
        runtime_settings.save(key, raw)
    assert not SiteSetting.objects.exists()


def test_invalid_saved_value_gives_the_default(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A row that no longer fits its setting is ignored with a warning."""
    SiteSetting.objects.create(key="TEST_COLOR", value="green")
    assert runtime_settings.get_str("TEST_COLOR") == "red"
    assert "Ignoring the saved TEST_COLOR" in caplog.text


def test_getters_refuse_other_types() -> None:
    """Asking for the wrong type is a mistake in the code."""
    with pytest.raises(TypeError):
        runtime_settings.get_int("FEATURE_ANNOUNCEMENTS")
    with pytest.raises(TypeError):
        runtime_settings.get_bool("TEST_SIZE")
    with pytest.raises(TypeError):
        runtime_settings.get_str("TEST_SIZE")


def test_secret_is_encrypted_and_masked_in_logs() -> None:
    """The database holds no readable secret, and logs hide it once it is read."""
    runtime_settings.save("TEST_SECRET", "correct-horse")
    assert "correct-horse" not in SiteSetting.objects.get().value
    assert runtime_settings.get_str("TEST_SECRET") == "correct-horse"
    assert "correct-horse" not in redact("sent correct-horse upstream")


def test_secret_with_another_key_counts_as_unset(
    settings: SettingsWrapper,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Losing the encryption key loses the secret, not the site."""
    runtime_settings.save("TEST_SECRET", "correct-horse")
    settings.FIELD_ENCRYPTION_KEY = Fernet.generate_key().decode()
    assert runtime_settings.resolve("TEST_SECRET").source is Source.DEFAULT
    assert "Ignoring the saved TEST_SECRET" in caplog.text


@pytest.mark.parametrize("key", ["", "not-a-key"])
def test_secret_needs_an_encryption_key(settings: SettingsWrapper, key: str) -> None:
    """Nothing is saved unencrypted."""
    settings.FIELD_ENCRYPTION_KEY = key
    with pytest.raises(SecretValueError, match="FIELD_ENCRYPTION_KEY"):
        runtime_settings.save("TEST_SECRET", "correct-horse")
    assert not SiteSetting.objects.exists()


def test_cache_outage_falls_back_to_the_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Settings still work, and can still be saved, without the cache."""

    def fail(*args: object, **kwargs: object) -> None:
        """Fail as an unreachable cache does."""
        raise ConnectionError

    runtime_settings.save("SITE_NAME", "Saved")
    for name in ("get", "set", "delete"):
        monkeypatch.setattr(caches["default"], name, fail)
    assert runtime_settings.get_str("SITE_NAME") == "Saved"
    runtime_settings.invalidate_cache()


def test_database_outage_gives_the_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Error pages can still be shown."""

    def fail() -> None:
        """Fail as an unreachable database does."""
        raise DatabaseError

    monkeypatch.setattr(SiteSetting.objects, "all", fail)
    assert runtime_settings.get_str("SITE_NAME") == "Django Template"


def test_registration_uses_each_definition() -> None:
    """The reference and ``.env.example`` are built from these."""
    env = Env({"TEST_SIZE": "9"})
    register_runtime_settings(env)
    registered = {var.name: var for var in env.variables}
    assert set(registered) == set(RUNTIME_SETTINGS)
    assert registered["TEST_SIZE"].type_name == "int"
    assert registered["TEST_SECRET"].secret
