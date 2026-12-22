"""Tests for masking secrets and for the log filters and JSON format."""

import json
import logging
import sys

import pytest

from config.env import Env
from core.log import redaction
from core.log.filters import RequestIdFilter, SecretRedactionFilter
from core.log.formatters import JsonFormatter
from core.log.redaction import REDACTED, redact, register_secrets


@pytest.fixture(autouse=True)
def restored_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forget the secrets each test registers."""
    monkeypatch.setattr(redaction, "_known_secrets", frozenset())


def make_record(message: str, *args: object, **extra: object) -> logging.LogRecord:
    """Return a record as a logger would create it, after both filters."""
    record = logging.LogRecord("app", logging.INFO, "f.py", 1, message, args, None)
    vars(record).update(extra)
    RequestIdFilter().filter(record)
    SecretRedactionFilter().filter(record)
    return record


@pytest.mark.parametrize(
    "text",
    [
        "token=hunter2",
        "?next=/&csrfmiddlewaretoken=hunter2&x=1",
        '{"password": "hunter2 hunter2", "a": 1}',
        "{'api_key': 'hunter2'}",
        "Authorization: Bearer hunter2",
        "authorization=Basic hunter2==",
        "'Authorization': 'Token hunter2'",
        "sent Bearer hunter2 upstream",
        "postgres://me:hunter2@db:5432/name",
        "redis://:hunter2@cache:6379/0",
        "GET /users/reset/MQ/hunter2/ HTTP/1.1",
        "GET /users/invite/hunter2/ HTTP/1.1",
        "Not Found: /users/setup/hunter2/",
        "Cookie: sessionid=hunter2; theme=dark",
        "FIELD_ENCRYPTION_KEY=hunter2",
    ],
)
def test_secret_shapes_are_masked(text: str) -> None:
    """Secrets are found by the text around them."""
    assert "hunter2" not in redact(text)
    assert REDACTED in redact(text)


@pytest.mark.parametrize(
    "text",
    [
        "Published post 12",
        "The password was changed",
        "GET /blog/my-first-post/?page=2 200",
        "cache_key=posts:12",
        "postgres://db:5432/name",
    ],
)
def test_ordinary_text_is_kept(text: str) -> None:
    """Text without a secret is unchanged."""
    assert redact(text) == text


def test_known_values_are_masked_anywhere() -> None:
    """Registered values are masked; very short ones are not."""
    register_secrets(["abcdefgh", "abcdefgh-longer", "abc"])
    assert redact("x abcdefgh-longer y") == f"x {REDACTED} y"
    assert redact("abc") == "abc"


def test_env_lists_only_secret_values_that_are_set() -> None:
    """Defaults and ordinary variables are not treated as secrets."""
    env = Env({"KEY": " value ", "NAME": "site"})
    env.get_str("KEY", default="", description="d", secret=True)
    env.get_str("OTHER", default="fallback", description="d", secret=True)
    env.get_str("NAME", default="", description="d")
    assert env.secret_values() == ["value"]


def test_filter_masks_arguments_and_extras() -> None:
    """Arguments and extras are masked as well as the message."""
    record = make_record(
        "url %s",
        "redis://:hunter2@cache",
        reset_token="hunter2",  # nosec B106  # not a real secret
        note="password=hunter2",
        count=3,
    )
    assert "hunter2" not in repr(vars(record))
    assert vars(record)["count"] == 3


def test_filter_masks_tracebacks() -> None:
    """The traceback reaches the formatter already masked."""
    try:
        raise ValueError("password=hunter2")
    except ValueError:
        record = logging.LogRecord("a", 40, "f", 1, "failed", (), sys.exc_info())
    SecretRedactionFilter().filter(record)
    output = JsonFormatter().format(record)
    assert "hunter2" not in output
    assert "ValueError" in json.loads(output)["exception"]


def test_filter_survives_a_bad_format_string() -> None:
    """A logging mistake is logged rather than raised."""
    assert "%d" in make_record("%d items", "three").getMessage()


def test_json_holds_plain_extras_only() -> None:
    """Objects are left out, and extras cannot replace the standard keys."""
    record = make_record("héllo\nworld", post=4, level="fake", thing=object())
    output = JsonFormatter().format(record)
    assert "\n" not in output
    data = json.loads(output)
    assert data["message"] == "héllo\nworld"
    assert (data["post"], data["level"], data["request_id"]) == (4, "INFO", "-")
    assert "thing" not in data
