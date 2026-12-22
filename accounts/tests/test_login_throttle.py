"""Tests for the limits on failed sign-ins."""

import secrets

import pytest
from django.contrib.auth import authenticate
from django.test import Client
from django.urls import reverse
from pytest_django.fixtures import SettingsWrapper

from accounts.models import AccountEvent, AccountEventKind
from accounts.services.login_throttle import clear_failures
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory

pytestmark = pytest.mark.django_db

LOCKED = "Too many failed attempts"
WRONG = secrets.token_urlsafe(16)


@pytest.fixture(autouse=True)
def low_limits(settings: SettingsWrapper) -> None:
    """Lock out sooner than the defaults do."""
    settings.LOGIN_MAX_FAILURES_PER_USERNAME = 2
    settings.LOGIN_MAX_FAILURES_PER_IP = 4


def sign_in(
    client: Client,
    username: str,
    password: str = WRONG,
    ip: str = "192.0.2.1",
    page: str = "login",
) -> str:
    """Submit a sign-in form and return the page, which is empty after a success."""
    response = client.post(
        reverse(page),
        {"username": username, "password": password},
        REMOTE_ADDR=ip,
    )
    return response.content.decode()


@pytest.mark.parametrize("page", ["login", "admin:login"])
def test_a_username_is_locked_out_on_the_site_and_in_the_admin(
    client: Client,
    page: str,
) -> None:
    """After the limit even the right password is refused, from any address."""
    user = UserFactory.create(is_staff=True)
    assert LOCKED not in sign_in(client, user.username, page=page)
    assert LOCKED in sign_in(client, user.username.upper(), page=page)
    assert LOCKED in sign_in(client, user.username, DEFAULT_PASSWORD, "192.0.2.2", page)
    assert "_auth_user_id" not in client.session
    assert authenticate(username=user.username, password=DEFAULT_PASSWORD) is None


def test_an_unknown_username_is_locked_out_the_same_way(client: Client) -> None:
    """A lockout does not tell whether the account exists."""
    sign_in(client, "nobody")
    assert LOCKED in sign_in(client, "nobody")


def test_an_address_is_locked_out_across_usernames(client: Client) -> None:
    """Trying one password on many accounts stops too, but only for that address."""
    user = UserFactory.create()
    for number in range(4):
        sign_in(client, f"guess{number}")
    assert LOCKED in sign_in(client, user.username, DEFAULT_PASSWORD)
    assert sign_in(client, user.username, DEFAULT_PASSWORD, "192.0.2.2") == ""


def test_a_sign_in_clears_the_username_but_not_the_address(client: Client) -> None:
    """Someone cannot reset the address's count with an account of their own."""
    user = UserFactory.create()
    for _ in range(3):
        sign_in(client, user.username)
        clear_failures(user.username)
        assert sign_in(client, user.username, DEFAULT_PASSWORD) == ""
    assert LOCKED in sign_in(client, "somebody-else")


def test_failures_and_the_lockout_are_recorded_once(client: Client) -> None:
    """Refused attempts add no events, so they cannot fill the log."""
    user = UserFactory.create()
    for _ in range(5):
        sign_in(client, user.username)
    events = AccountEvent.objects.filter(user=user).order_by("pk")
    assert [event.kind for event in events] == [
        AccountEventKind.CREATED,
        AccountEventKind.SIGN_IN_FAILED,
        AccountEventKind.SIGN_IN_FAILED,
        AccountEventKind.LOCKED_OUT,
    ]
    assert {event.ip_address for event in events} == {None, "192.0.2.1"}


def test_an_unknown_username_is_not_written_down(
    client: Client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """It may be a password typed into the wrong field."""
    typed = secrets.token_urlsafe(16)
    with caplog.at_level("INFO", logger="accounts"):
        sign_in(client, typed)
    assert AccountEvent.objects.get().user_id is None
    assert "sign_in_failed" in caplog.text
    assert typed not in caplog.text
