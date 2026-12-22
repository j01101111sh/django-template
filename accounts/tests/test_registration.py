"""Tests for the registration modes and the limit on open sign-up."""

import secrets
from datetime import timedelta

import pytest
import time_machine
from django.test import Client
from django.urls import reverse
from pytest_django import Settings

from accounts.models import User
from core.services import runtime_settings

pytestmark = pytest.mark.django_db


def details(username: str) -> dict[str, str]:
    """Return a filled-in sign-up form."""
    password = secrets.token_urlsafe(16)
    return {"username": username, "password1": password, "password2": password}


def sign_up(client: Client, username: str, **headers: str) -> int:
    """Submit the sign-up form and return the status code."""
    return client.post(
        reverse("signup"),
        details(username),
        headers=headers,
    ).status_code


@pytest.mark.parametrize(
    ("mode", "text"),
    [
        (None, "You Need an Invite"),
        ("invite_only", "You Need an Invite"),
        ("disabled", "Registration Is Closed"),
    ],
)
def test_sign_up_is_refused_unless_open(
    client: Client,
    mode: str | None,
    text: str,
) -> None:
    """The page says why, a submitted form does nothing, and no page links to it."""
    if mode is not None:
        runtime_settings.save("REGISTRATION_MODE", mode)
    url = reverse("signup")
    page = client.get(url)
    assert page.status_code == 403
    assert text in page.content.decode()
    assert sign_up(client, "newcomer") == 403
    assert not User.objects.exists()
    for name in ("splash", "login"):
        assert url not in client.get(reverse(name)).content.decode()


def test_opening_registration_takes_effect_at_once(client: Client) -> None:
    """Staff save the mode, and the links and the page appear."""
    runtime_settings.save("REGISTRATION_MODE", "open")
    url = reverse("signup")
    # The header and the menu on small screens; the login page has one of its own.
    assert client.get(reverse("splash")).content.decode().count(url) == 2
    assert client.get(reverse("login")).content.decode().count(url) == 3
    assert sign_up(client, "newcomer") == 302
    assert User.objects.filter(username="newcomer").exists()


@pytest.mark.usefixtures("open_registration")
def test_open_sign_up_is_limited_per_address(
    client: Client,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Only valid forms count, and another address is not affected."""
    settings.SIGNUP_MAX_PER_IP = 2
    settings.CLIENT_IP_HEADER = "X-Real-IP"
    here = {"X-Real-IP": "192.0.2.1"}
    for _ in range(3):
        assert sign_up(client, "not valid!", **here) == 200
    assert [sign_up(client, name, **here) for name in ("a1", "a2")] == [302, 302]

    refused = client.post(reverse("signup"), details("a3"), headers=here)
    assert refused.status_code == 429
    assert "Too many accounts were created" in refused.content.decode()
    assert "Too many sign-ups: ip=192.0.2.1" in caplog.text
    assert sign_up(client, "b1", **{"X-Real-IP": "192.0.2.2"}) == 302
    assert set(User.objects.values_list("username", flat=True)) == {"a1", "a2", "b1"}


@pytest.mark.usefixtures("open_registration")
def test_visitors_with_unknown_addresses_share_a_limit(
    client: Client,
    settings: Settings,
) -> None:
    """A site that forgot CLIENT_IP_HEADER is still protected."""
    settings.SIGNUP_MAX_PER_IP = 1
    settings.SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    assert [sign_up(client, name) for name in ("a1", "a2")] == [302, 429]


@pytest.mark.usefixtures("open_registration")
def test_the_limit_ends_with_the_window(
    client: Client,
    settings: Settings,
    clock: time_machine.Traveller,
) -> None:
    """The window comes from SIGNUP_WINDOW_SECONDS.

    Redis keeps its own clock, so this uses a cache that follows the test's.
    """
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": secrets.token_hex(8),
        },
    }
    settings.SIGNUP_MAX_PER_IP = 1
    settings.SIGNUP_WINDOW_SECONDS = 60
    assert [sign_up(client, name) for name in ("a1", "a2")] == [302, 429]
    clock.shift(timedelta(seconds=61))
    assert sign_up(client, "a3") == 302
