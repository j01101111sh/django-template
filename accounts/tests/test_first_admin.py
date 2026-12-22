"""Tests for creating the first administrator."""

import secrets
from datetime import timedelta
from io import StringIO

import pytest
import time_machine
from django.conf import settings as django_settings
from django.core.management import CommandError, call_command
from django.test import Client
from django.urls import reverse
from pytest_django import Settings

from accounts.models import SetupToken, User
from accounts.services.first_admin import ensure_first_admin
from accounts.tests.factories import SetupTokenFactory, UserFactory
from core.services.startup import migrate_and_run_hooks

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_password(settings: Settings) -> str:
    """Name an administrator in the environment, and return the password."""
    settings.ADMIN_USERNAME = "boss"
    password = secrets.token_urlsafe(16)
    settings.ADMIN_PASSWORD = password
    return password


def make_link() -> str:
    """Run the command, and return the path of the link it prints."""
    out = StringIO()
    call_command("create_setup_link", stdout=out)
    url = out.getvalue().splitlines()[-1]
    assert url.startswith("http://localhost:8000/")
    return url.removeprefix("http://localhost:8000")


def claim(client: Client, path: str, username: str = "boss") -> int:
    """Submit the setup form, and return the status code."""
    password = secrets.token_urlsafe(16)
    data = {
        "username": username,
        "email": "boss@example.com",
        "password1": password,
        "password2": password,
    }
    return client.post(path, data).status_code


def test_a_start_creates_the_admin_once(
    admin_password: str,
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A later start with another password changes nothing."""
    migrate_and_run_hooks(django_settings.STARTUP_HOOKS)
    settings.ADMIN_PASSWORD = secrets.token_urlsafe(16)
    settings.ADMIN_USERNAME = "second"
    migrate_and_run_hooks(django_settings.STARTUP_HOOKS)
    user = User.objects.get()
    assert (user.username, user.is_staff, user.is_superuser) == ("boss", True, True)
    assert user.check_password(admin_password)
    assert admin_password not in caplog.text


@pytest.mark.usefixtures("admin_password")
def test_a_taken_username_is_left_alone(caplog: pytest.LogCaptureFixture) -> None:
    """A member does not become an administrator by having the right name."""
    member = UserFactory.create(username="boss")
    ensure_first_admin()
    member.refresh_from_db()
    assert not member.is_superuser
    assert User.objects.count() == 1
    assert "already exists" in caplog.text


@pytest.mark.usefixtures("admin_password")
def test_a_weak_password_is_refused(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The site still starts, and the log says why there is no administrator."""
    settings.ADMIN_PASSWORD = "boss1"  # nosec B105  # weak on purpose
    ensure_first_admin()
    assert not User.objects.exists()
    assert "too short" in caplog.text
    assert "boss1" not in caplog.text


@pytest.mark.usefixtures("admin_password")
@pytest.mark.parametrize("missing", ["ADMIN_USERNAME", "ADMIN_PASSWORD"])
def test_a_start_without_both_variables_says_what_to_do(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
    missing: str,
) -> None:
    """One variable alone creates nothing. With an administrator, all is quiet."""
    setattr(settings, missing, "")
    ensure_first_admin()
    assert not User.objects.exists()
    assert "create_setup_link" in caplog.text
    assert not SetupToken.objects.exists()

    UserFactory.create(is_superuser=True)
    caplog.clear()
    ensure_first_admin()
    assert not caplog.text


def test_a_setup_link_creates_the_admin_once(
    client: Client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The account can open the admin, and the link never works again."""
    path = make_link()
    token = path.split("/")[-2]
    page = client.get(path)
    assert "Create the Administrator" in page.content.decode()
    assert "no-store" in page.headers["Cache-Control"]
    assert claim(client, path, "not valid!") == 200
    assert claim(client, path) == 302
    assert "Log in with it." in client.get(reverse("login")).content.decode()
    user = User.objects.get()
    assert user.email == "boss@example.com"
    assert (user.is_staff, user.is_superuser) == (True, True)
    assert not SetupToken.objects.exists()
    assert token not in caplog.text
    assert client.get(path).status_code == 404


def test_a_newer_link_replaces_the_last(client: Client) -> None:
    """Only a hash is saved, so the command cannot show the same link again."""
    old, new = make_link(), make_link()
    assert new.split("/")[-2] not in str(SetupToken.objects.values().get())
    assert client.get(old).status_code == 404
    assert client.get(new).status_code == 200


def test_a_setup_link_expires(client: Client, clock: time_machine.Traveller) -> None:
    """A forgotten link does not stay open for ever."""
    path = make_link()
    clock.shift(timedelta(hours=24))
    assert client.get(path).status_code == 404
    assert claim(client, path) == 404
    assert not User.objects.exists()


@pytest.mark.parametrize("checked", [True, False])
def test_nothing_works_once_there_is_an_admin(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
    checked: bool,
) -> None:
    """Also if the administrator appeared while the form was open."""
    path = make_link()
    UserFactory.create(is_superuser=True)
    if not checked:
        monkeypatch.setattr("accounts.views.setup.setup_link_works", lambda _: True)
    assert claim(client, path, "intruder") == 404
    assert not User.objects.filter(username="intruder").exists()
    with pytest.raises(CommandError, match="already has an administrator"):
        make_link()


def test_the_row_describes_itself_without_the_hash() -> None:
    """For the shell, where someone might copy it."""
    row = SetupTokenFactory.create()
    assert str(row).startswith("Setup link until 2")
    assert row.token_hash not in str(row)
