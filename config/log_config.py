"""Build the ``LOGGING`` setting: everything goes to the console, through one handler.

The handler adds the request ID and masks secrets before any formatter runs, so no
logger can bypass either step.
"""

import re
from collections.abc import Mapping
from typing import Any

from django.core.exceptions import ImproperlyConfigured

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
LOG_FORMATS = ("text", "json")

_LOGGER_NAME = re.compile(r"\w+(\.\w+)*")


def _one_of(name: str, value: str, allowed: tuple[str, ...]) -> str:
    """Return ``value``, or raise ``ImproperlyConfigured`` if it is not allowed."""
    if value not in allowed:
        raise ImproperlyConfigured(
            f"{name} must be one of {', '.join(allowed)}, not {value!r}",
        )
    return value


def parse_level(raw: str) -> str:
    """Return the level named by ``raw``, in upper case."""
    return _one_of("LOG_LEVEL", raw.upper(), LOG_LEVELS)


def parse_format(raw: str) -> str:
    """Return the format named by ``raw``: ``text`` or ``json``."""
    return _one_of("LOG_FORMAT", raw.lower(), LOG_FORMATS)


def parse_logger_levels(entries: list[str]) -> dict[str, str]:
    """Return ``{logger: level}`` from entries such as ``django.request=ERROR``."""
    levels: dict[str, str] = {}
    for entry in entries:
        name, separator, level = (part.strip() for part in entry.partition("="))
        if not separator or not _LOGGER_NAME.fullmatch(name):
            raise ImproperlyConfigured(
                f"LOG_LEVELS entries must look like logger.name=LEVEL, not {entry!r}",
            )
        levels[name] = _one_of(f"LOG_LEVELS for {name}", level.upper(), LOG_LEVELS)
    return levels


def build_logging(
    *,
    level: str,
    log_format: str,
    logger_levels: Mapping[str, str],
) -> dict[str, Any]:
    """Return the ``LOGGING`` setting.

    Args:
        level: The level for every logger without one of its own.
        log_format: ``text`` or ``json``.
        logger_levels: Levels for single loggers, which win over everything else.
    """
    # Django and Gunicorn give these loggers handlers of their own. Emptying the
    # list and propagating sends their records through the console handler instead.
    loggers: dict[str, dict[str, Any]] = {
        name: {"handlers": [], "propagate": True, "level": level}
        for name in ("django", "django.server", "gunicorn.error", "gunicorn.access")
    }
    # runserver's request lines are useful; Gunicorn's are off unless asked for.
    loggers["django.server"]["level"] = "INFO"
    loggers["gunicorn.access"]["level"] = "WARNING"
    for name, logger_level in logger_levels.items():
        loggers.setdefault(name, {})["level"] = logger_level
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "request_id": {"()": "core.log.filters.RequestIdFilter"},
            "redact_secrets": {"()": "core.log.filters.SecretRedactionFilter"},
        },
        "formatters": {
            "text": {
                "format": "{asctime} {levelname} [{request_id}] {name}: {message}",
                "style": "{",
            },
            "json": {"()": "core.log.formatters.JsonFormatter"},
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "filters": ["request_id", "redact_secrets"],
                "formatter": log_format,
            },
        },
        "root": {"handlers": ["console"], "level": level},
        "loggers": loggers,
    }
