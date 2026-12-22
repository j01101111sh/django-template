"""Tests for ``/healthz`` and ``/readyz`` as a probe sees them."""

from http import HTTPStatus

import pytest
from django.test import Client
from pytest_django.fixtures import SettingsWrapper
from pytest_django.live_server_helper import LiveServer

from accounts.tests.factories import UserFactory
from core.health_paths import HEALTHZ_PATH, READYZ_PATH
from core.services.readiness import CheckResult
from core.views import readyz
from scripts.healthcheck import is_healthy

BOTH = pytest.mark.parametrize("path", [HEALTHZ_PATH, READYZ_PATH])


def test_healthz_needs_no_database(client: Client) -> None:
    """It answers in a test that may not use the database."""
    response = client.get(HEALTHZ_PATH)
    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_readyz_lists_the_checks(client: Client) -> None:
    """All checks pass on a migrated database."""
    response = client.get(READYZ_PATH)
    assert response.status_code == HTTPStatus.OK
    assert response.json() == {
        "status": "ok",
        "checks": {
            "database": {"ok": True},
            "cache": {"ok": True},
            "migrations": {"ok": True},
        },
    }


def test_readyz_names_the_failing_check(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """One failure is enough for a 503, and the body says which it is."""
    results = [
        CheckResult("database", ok=True),
        CheckResult("cache", ok=False, reason="cache is unreachable"),
    ]
    monkeypatch.setattr(readyz, "run_readiness_checks", lambda: results)
    response = client.get(READYZ_PATH)
    assert response.status_code == HTTPStatus.SERVICE_UNAVAILABLE
    assert response.json() == {
        "status": "unavailable",
        "checks": {
            "database": {"ok": True},
            "cache": {"ok": False, "reason": "cache is unreachable"},
        },
    }


@BOTH
@pytest.mark.django_db
def test_probes_skip_hosts_redirects_sessions_and_users(
    path: str,
    settings: SettingsWrapper,
) -> None:
    """A signed-in probe on an unknown host is answered without its session."""
    settings.ALLOWED_HOSTS = ["example.com"]
    settings.SECURE_SSL_REDIRECT = True
    client = Client(headers={"host": "10.0.0.7:8000"})
    user = UserFactory.create()
    client.force_login(user)
    response = client.get(path)
    assert response.status_code == HTTPStatus.OK
    assert not hasattr(response.wsgi_request, "session")
    assert not hasattr(response.wsgi_request, "user")
    assert "no-store" in response["Cache-Control"]
    assert "X-Request-ID" in response


@pytest.mark.django_db
def test_other_paths_still_check_the_host(settings: SettingsWrapper) -> None:
    """Only the exact probe paths are exempt."""
    settings.ALLOWED_HOSTS = ["example.com"]
    client = Client(headers={"host": "10.0.0.7:8000"})
    for path in ("/", f"{HEALTHZ_PATH}/", f"{READYZ_PATH}/"):
        assert client.get(path).status_code == HTTPStatus.BAD_REQUEST


@BOTH
def test_probes_are_read_only(path: str, client: Client) -> None:
    """A POST is refused."""
    assert client.post(path).status_code == HTTPStatus.METHOD_NOT_ALLOWED


@pytest.mark.enable_socket
@pytest.mark.django_db
def test_container_health_check(
    live_server: LiveServer,
    settings: SettingsWrapper,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The Dockerfile's script passes against a running server, whatever its hosts."""
    settings.ALLOWED_HOSTS = ["example.com"]
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    assert is_healthy(live_server.thread.port)


@pytest.mark.enable_socket
def test_container_health_check_fails_without_a_server() -> None:
    """Nothing listens on port 1, so the script reports a failure."""
    assert not is_healthy(1)
