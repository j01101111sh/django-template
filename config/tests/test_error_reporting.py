"""Tests for optional error reporting. Nothing here reaches the network."""

import json
import logging
from collections.abc import Generator
from typing import Any, override

import pytest
import sentry_sdk
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from config.error_reporting import start_error_reporting

DSN = "https://public@sentry.example/1"
# Made-up values that must not be reported. They are up here, because an event quotes
# the source lines around the error.
MARKER = "hunter" + "2"
EMAIL = "someone@example.com"
API_KEY = 12345


class RecordingTransport(Transport):
    """Keeps what would have been sent."""

    sent: list[dict[str, Any]]

    @override
    def __init__(self, options: dict[str, Any] | None = None) -> None:
        """Start with nothing sent."""
        super().__init__(options)
        self.sent = []

    @override
    def capture_envelope(self, envelope: Envelope) -> None:
        """Keep the events in ``envelope``."""
        self.sent += [
            json.loads(item.payload.get_bytes())
            for item in envelope.items
            if item.type == "event"
        ]


@pytest.fixture(autouse=True)
def sentry_off_afterwards() -> Generator[None]:
    """Turn Sentry off again after each test."""
    init = sentry_sdk.init  # A test may patch it.
    yield
    init()


def test_off_without_a_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    """The SDK is not even started."""
    monkeypatch.setattr(sentry_sdk, "init", pytest.fail)
    assert start_error_reporting("", environment="test") is False


def test_invalid_dsn_only_warns(caplog: pytest.LogCaptureFixture) -> None:
    """A typo leaves the app running with reporting off."""
    assert start_error_reporting("not-a-dsn", environment="test") is False
    assert "SENTRY_DSN is not a valid DSN" in caplog.text


def test_reports_are_scrubbed() -> None:
    """An event keeps the error and drops secrets, people and local variables."""
    assert start_error_reporting(DSN, environment="test")
    client = sentry_sdk.get_client()
    transport = RecordingTransport()
    client.transport = transport
    local_value = "local-" + "only"
    sentry_sdk.set_user({"email": EMAIL})
    sentry_sdk.set_extra("api_key", API_KEY)
    logging.getLogger("app").warning("password=%s", MARKER)
    try:
        raise ValueError(f"token={MARKER} {len(local_value)}")
    except ValueError:
        sentry_sdk.capture_exception()

    [event] = transport.sent
    text = json.dumps(event)
    assert "ValueError" in text
    assert event["environment"] == "test"
    assert MARKER not in text
    assert EMAIL not in text
    assert local_value not in text
    assert str(API_KEY) not in text
    assert "server_name" not in event
    assert "request" not in event
