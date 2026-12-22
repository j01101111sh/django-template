"""Find the value of each runtime setting: environment, then database, then default.

Saved values are cached together. The entry is dropped whenever one is saved or
deleted, so every process sees a change on its next read. ``QuerySet.update`` and
``bulk_create`` skip that; call ``invalidate_cache`` after them.
"""

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from django.core.cache import caches
from django.db import DatabaseError

from config.env import env
from config.runtime_settings import RUNTIME_SETTINGS, RuntimeSetting, SettingValue
from core.log.redaction import register_secret
from core.models import SiteSetting
from core.services.secret_values import SecretValueError, decrypt, encrypt

logger = logging.getLogger(__name__)

CACHE_KEY = "runtime-settings"
# Short, because a read that overlaps a save can put the old values back.
CACHE_SECONDS = 60


class Source(StrEnum):
    """Where a value came from."""

    ENVIRONMENT = "environment"
    DATABASE = "database"
    DEFAULT = "default"


@dataclass(frozen=True, slots=True)
class ResolvedSetting:
    """A setting's value and where it came from."""

    setting: RuntimeSetting
    value: SettingValue
    source: Source


def is_locked(key: str) -> bool:
    """Return whether the environment sets ``key``, so the admin cannot."""
    return env.raw(key) is not None


def resolve_many(keys: Iterable[str]) -> dict[str, ResolvedSetting]:
    """Return the value of each of ``keys``, reading saved values once."""
    saved = _saved_values()
    return {key: _resolve(RUNTIME_SETTINGS[key], saved.get(key)) for key in keys}


def resolve(key: str) -> ResolvedSetting:
    """Return the value of ``key`` and where it came from."""
    return resolve_many([key])[key]


def get_str(key: str) -> str:
    """Return the value of a text setting."""
    value = resolve(key).value
    if not isinstance(value, str):
        raise TypeError(f"{key} is not a text setting")
    return value


def get_int(key: str) -> int:
    """Return the value of an integer setting."""
    value = resolve(key).value
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{key} is not an integer setting")
    return value


def get_bool(key: str) -> bool:
    """Return the value of a boolean setting."""
    value = resolve(key).value
    if not isinstance(value, bool):
        raise TypeError(f"{key} is not a boolean setting")
    return value


def to_stored(setting: RuntimeSetting, raw: str) -> str:
    """Return ``raw`` as it is saved: checked, and encrypted if it is secret.

    Raises:
        ValueError: If ``raw`` is not valid for the setting.
        SecretValueError: If the setting is secret and cannot be encrypted.
    """
    text = setting.serialize(setting.parse(raw))
    return encrypt(text) if setting.secret else text


def save(key: str, raw: str) -> None:
    """Save ``raw`` as the value of ``key``. Raises like ``to_stored``."""
    value = to_stored(RUNTIME_SETTINGS[key], raw)
    SiteSetting.objects.update_or_create(key=key, defaults={"value": value})


def invalidate_cache() -> None:
    """Drop the cached values, so the next read loads them again."""
    try:
        caches["default"].delete(CACHE_KEY)
    except Exception:  # Each cache backend raises its own errors.
        logger.warning("Could not clear cached runtime settings", exc_info=True)


def _saved_values() -> dict[str, str]:
    """Return the saved values by key, still encrypted where secret.

    Every page needs these, error pages included, so a cache or database that is
    down gives defaults rather than another error.
    """
    cache = caches["default"]
    try:
        cached = cache.get(CACHE_KEY)
    except Exception:  # Each cache backend raises its own errors.
        logger.warning("Could not read cached runtime settings", exc_info=True)
        cached = None
    if isinstance(cached, dict):
        return {str(key): str(value) for key, value in cached.items()}
    try:
        saved = {row.key: row.value for row in SiteSetting.objects.all()}
    except DatabaseError:
        logger.warning("Could not load runtime settings; using defaults", exc_info=True)
        return {}
    try:
        cache.set(CACHE_KEY, saved, CACHE_SECONDS)
    except Exception:  # Each cache backend raises its own errors.
        logger.warning("Could not cache runtime settings", exc_info=True)
    return saved


def _resolve(setting: RuntimeSetting, saved: str | None) -> ResolvedSetting:
    """Choose between the environment, the saved value and the default."""
    raw = env.raw(setting.key)
    if raw is not None:
        return ResolvedSetting(setting, setting.parse(raw), Source.ENVIRONMENT)
    if saved is not None:
        try:
            text = decrypt(saved) if setting.secret else saved
            value = setting.parse(text)
        except (SecretValueError, ValueError) as error:
            # The definition or the encryption key changed since it was saved. The
            # error is left out of the log when it could quote a secret.
            reason = error if isinstance(error, SecretValueError) else "invalid value"
            logger.warning("Ignoring the saved %s: %s", setting.key, reason)
        else:
            if setting.secret:
                register_secret(text)
            return ResolvedSetting(setting, value, Source.DATABASE)
    return ResolvedSetting(setting, setting.default, Source.DEFAULT)
