"""Tests for request IDs and the slow and failed request lines."""

import logging
import re

import pytest
from django.http import HttpRequest, HttpResponse
from django.test import Client, RequestFactory
from pytest_django.fixtures import SettingsWrapper

from core.log.context import NO_REQUEST_ID, current_request_id
from core.log.filters import RequestIdFilter
from core.middleware import RequestIdMiddleware, RequestSummaryMiddleware

SUMMARY_LOGGER = "core.middleware.request_summary"


def summaries(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return the summary lines logged so far."""
    return [r.getMessage() for r in caplog.records if r.name == SUMMARY_LOGGER]


def test_each_request_has_its_own_id() -> None:
    """The ID is current during the request, returned in a header, then cleared."""
    seen: list[str] = []

    def view(request: HttpRequest) -> HttpResponse:
        """Note the current ID."""
        seen.append(current_request_id.get())
        return HttpResponse()

    middleware = RequestIdMiddleware(view)
    request = RequestFactory().get("/", headers={"X-Request-ID": "forged"})
    headers = [middleware(request)["X-Request-ID"] for _ in range(2)]
    assert headers == seen
    assert len(set(seen)) == 2
    assert all(re.fullmatch(r"[0-9a-f]{16}", request_id) for request_id in seen)
    assert current_request_id.get() == NO_REQUEST_ID


@pytest.mark.django_db
def test_line_logged_after_the_middleware_has_the_id(
    client: Client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Django's own "Not Found" line can still be matched to its request."""
    response = client.get("/no-such-page/")
    record = next(r for r in caplog.records if r.name == "django.request")
    RequestIdFilter().filter(record)
    assert vars(record)["request_id"] == response["X-Request-ID"]


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (1.999, []),
        (2.0, ["Request GET /x/ status=200 duration_ms=2000 slow=true"]),
    ],
)
def test_only_a_slow_request_logs_a_summary(
    seconds: float,
    expected: list[str],
    monkeypatch: pytest.MonkeyPatch,
    settings: SettingsWrapper,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The line appears from ``SLOW_REQUEST_MS`` on, and leaves out the query."""
    settings.SLOW_REQUEST_MS = 2000
    clock = iter([100.0, 100.0 + seconds])
    monkeypatch.setattr(f"{SUMMARY_LOGGER}.time.monotonic", lambda: next(clock))
    middleware = RequestSummaryMiddleware(lambda request: HttpResponse())
    middleware(RequestFactory().get("/x/?email=someone"))
    assert summaries(caplog) == expected


def test_server_error_logs_a_summary(caplog: pytest.LogCaptureFixture) -> None:
    """A 5xx response is logged however quick it was."""
    middleware = RequestSummaryMiddleware(lambda request: HttpResponse(status=503))
    with caplog.at_level(logging.WARNING):
        middleware(RequestFactory().post("/x/"))
    [line] = summaries(caplog)
    assert line.startswith("Request POST /x/ status=503")
    assert line.endswith("slow=false")
