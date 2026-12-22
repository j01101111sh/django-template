"""Tests for the ``LOGGING`` setting."""

import json
import logging
import logging.config
from collections.abc import Generator

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.log_config import (
    build_logging,
    parse_format,
    parse_level,
    parse_logger_levels,
)
from config.tests.test_settings import PROD_ENV, run_with_env

LOG_A_LINE = (
    "import django; django.setup(); import logging; "
    "logging.getLogger('blog').info('hello')"
)


@pytest.fixture
def restored_loggers() -> Generator[None]:
    """Put the logger settings back after a test applies its own."""
    names = ("", "django", "django.server", "gunicorn.error", "gunicorn.access", "blog")
    loggers = [logging.getLogger(name) for name in names]
    before = [(log.level, log.handlers[:], log.propagate) for log in loggers]
    yield
    for log, (level, handlers, propagate) in zip(loggers, before, strict=True):
        log.setLevel(level)
        log.handlers[:] = handlers
        log.propagate = propagate


@pytest.mark.usefixtures("restored_loggers")
def test_every_logger_reaches_the_one_console_handler() -> None:
    """Django and Gunicorn keep no handlers of their own."""
    logging.config.dictConfig(
        build_logging(
            level="WARNING",
            log_format="text",
            logger_levels={"gunicorn.access": "INFO", "blog": "DEBUG"},
        ),
    )
    for name in ("django", "django.server", "gunicorn.error", "gunicorn.access"):
        assert logging.getLogger(name).handlers == []
        assert logging.getLogger(name).propagate
    assert len(logging.getLogger().handlers) == 1
    assert logging.getLogger("django.request").getEffectiveLevel() == logging.WARNING
    assert logging.getLogger("gunicorn.access").level == logging.INFO
    assert logging.getLogger("blog.views").getEffectiveLevel() == logging.DEBUG


def test_logger_levels_are_parsed() -> None:
    """Each entry sets one logger, and levels may be in lower case."""
    assert parse_logger_levels(["blog=debug", " django.request = ERROR"]) == {
        "blog": "DEBUG",
        "django.request": "ERROR",
    }


@pytest.mark.parametrize("entry", ["blog", "=DEBUG", "blog=LOUD", "b log=INFO"])
def test_bad_logger_level_stops_startup(entry: str) -> None:
    """The error names the variable."""
    with pytest.raises(ImproperlyConfigured, match="LOG_LEVELS"):
        parse_logger_levels([entry])


def test_bad_level_or_format_stops_startup() -> None:
    """The error names the variable."""
    with pytest.raises(ImproperlyConfigured, match="LOG_LEVEL must"):
        parse_level("LOUD")
    with pytest.raises(ImproperlyConfigured, match="LOG_FORMAT must"):
        parse_format("xml")


@pytest.mark.parametrize(
    ("module", "log_format", "is_json"),
    [
        ("dev", "", False),
        ("prod", "", True),
        ("dev", "json", True),
        ("prod", "text", False),
    ],
)
def test_format_of_each_environment(
    module: str,
    log_format: str,
    is_json: bool,
) -> None:
    """Development logs text and production JSON, unless ``LOG_FORMAT`` is set."""
    result = run_with_env(
        f"import os; os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.{module}'; "
        + LOG_A_LINE,
        **(PROD_ENV | {"LOG_FORMAT": log_format}),
    )
    assert result.returncode == 0, result.stderr
    line = result.stderr.strip()
    if is_json:
        assert json.loads(line)["message"] == "hello"
    else:
        assert line.endswith("INFO [-] blog: hello")
