"""Tests for reset links, from staff and by email."""

import re
import secrets

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.exceptions import PermissionDenied
from django.test import Client, RequestFactory
from django.urls import reverse
from pytest_django.fixtures import SettingsWrapper

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.services import reset_email
from accounts.services.login_throttle import is_locked_out, record_failure
from accounts.services.reset_links import create_link_as_staff, reset_url
from accounts.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

USERS = "admin:accounts_user_changelist"


@pytest.fixture
def mail_server(settings: SettingsWrapper) -> None:
    """Turn email reset on. Django's test runner collects what is sent."""
    settings.EMAIL_URL = "smtp://mail.example.com"


def path_of(url: str) -> str:
    """Return a link's path, which is what the test client takes."""
    return url.removeprefix("http://localhost:8000")


def staff_user() -> User:
    """Return a member of staff who may change users, but is no superuser."""
    staff, _ = UserFactory.create(is_staff=True)
    staff.user_permissions.add(
        *Permission.objects.filter(codename__in=["change_user", "view_user"]),
    )
    return User.objects.get(pk=staff.pk)


def choose_password(client: Client, url: str) -> str:
    """Open a reset link, submit a new password and return it."""
    form = client.get(path_of(url), follow=True)
    assert "Choose a New Password" in form.content.decode()
    new = secrets.token_urlsafe(16)
    response = client.post(
        form.redirect_chain[-1][0],
        {"new_password1": new, "new_password2": new},
        follow=True,
    )
    assert "Log in with it." in response.content.decode()
    return new


def test_a_link_works_once_and_ends_a_lockout(
    client: Client,
    settings: SettingsWrapper,
) -> None:
    """The new password works at once, and the link never again."""
    settings.LOGIN_MAX_FAILURES_PER_USERNAME = 1
    user, _ = UserFactory.create()
    record_failure(username=user.username, ip=None)
    url = reset_url(user)
    new = choose_password(client, url)
    user.refresh_from_db()
    assert user.check_password(new)
    assert not is_locked_out(username=user.username, ip=None)
    assert AccountEvent.objects.filter(
        user=user,
        kind=AccountEventKind.PASSWORD_RESET,
    ).exists()
    again = client.get(path_of(url), follow=True)
    assert "This Link No Longer Works" in again.content.decode()


def test_a_newer_sign_in_ends_a_link(client: Client) -> None:
    """Someone who remembers the password makes the link useless."""
    user, _ = UserFactory.create()
    url = reset_url(user)
    client.force_login(user)
    page = client.get(path_of(url), follow=True)
    assert "This Link No Longer Works" in page.content.decode()


def test_staff_create_a_link_in_the_admin(client: Client) -> None:
    """The action shows the link and records who made it."""
    staff = staff_user()
    user, _ = UserFactory.create()
    client.force_login(staff)
    response = client.post(
        reverse(USERS),
        {"action": "create_reset_link", "_selected_action": [user.pk]},
        follow=True,
    )
    found = re.search(
        r"http://localhost:8000/\S+/reset/[^\s<]+",
        response.content.decode(),
    )
    assert found is not None
    event = AccountEvent.objects.filter(kind=AccountEventKind.RESET_LINK_CREATED).get()
    assert (event.user_id, event.actor_id) == (user.pk, staff.pk)
    choose_password(Client(), found[0])


def test_the_admin_action_takes_one_user(client: Client) -> None:
    """Links for several people at once would be easy to mix up."""
    client.force_login(staff_user())
    users = [UserFactory.create()[0].pk for _ in range(2)]
    response = client.post(
        reverse(USERS),
        {"action": "create_reset_link", "_selected_action": users},
        follow=True,
    )
    assert "Select one user." in response.content.decode()


def test_the_admin_action_shows_a_refusal(client: Client) -> None:
    """Staff who are no superuser cannot take over a superuser's account."""
    client.force_login(staff_user())
    superuser, _ = UserFactory.create(is_superuser=True)
    response = client.post(
        reverse(USERS),
        {"action": "create_reset_link", "_selected_action": [superuser.pk]},
        follow=True,
    )
    text = response.content.decode()
    assert "Only a superuser can reset" in text
    assert "/reset/" not in text


def test_who_may_create_a_link() -> None:
    """The service checks for itself, whoever calls it."""
    request = RequestFactory().get("/")
    member, _ = UserFactory.create()
    inactive, _ = UserFactory.create(is_active=False)
    with pytest.raises(PermissionDenied, match="may not create"):
        create_link_as_staff(member, inactive, request)
    with pytest.raises(PermissionDenied, match="not active"):
        create_link_as_staff(staff_user(), inactive, request)
    assert not AccountEvent.objects.filter(
        kind=AccountEventKind.RESET_LINK_CREATED,
    ).exists()


def test_email_reset_is_off_without_a_mail_server(client: Client) -> None:
    """The pages do not exist, and the login page says what to do instead."""
    assert client.get(reverse("password_reset")).status_code == 404
    assert client.get(reverse("password_reset_done")).status_code == 404
    login = client.get(reverse("login")).content.decode()
    assert "Ask an administrator" in login
    assert reverse("password_reset") not in login


@pytest.mark.usefixtures("mail_server")
def test_an_email_brings_a_working_link(client: Client) -> None:
    """The mail goes to the account's address and its link works."""
    user, _ = UserFactory.create(email="member@example.com")
    assert reverse("password_reset") in client.get(reverse("login")).content.decode()
    response = client.post(
        reverse("password_reset"),
        {"email": "Member@example.com"},
        follow=True,
    )
    assert "Check Your Email" in response.content.decode()
    (message,) = mail.outbox
    assert message.to == ["member@example.com"]
    assert message.subject == "Reset your Django Template password"
    assert user.username in message.body
    found = re.search(r"http://\S+", str(message.body))
    assert found is not None
    choose_password(client, found[0])
    assert AccountEvent.objects.filter(
        user=user,
        kind=AccountEventKind.RESET_EMAILED,
    ).exists()


@pytest.mark.usefixtures("mail_server")
def test_an_unknown_address_gets_the_same_answer(client: Client) -> None:
    """The page does not tell who has an account."""
    user, _ = UserFactory.create()
    pages = [
        client.post(reverse("password_reset"), {"email": email})
        for email in (user.email, "nobody@example.com")
    ]
    assert pages[0].status_code == pages[1].status_code == 302
    assert pages[0].headers["Location"] == pages[1].headers["Location"]
    assert len(mail.outbox) == 1


@pytest.mark.usefixtures("mail_server")
def test_requests_are_limited_per_mailbox_and_per_address(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nobody can flood a mailbox, or many of them."""
    monkeypatch.setattr(reset_email, "MAX_REQUESTS_PER_ADDRESS", 1)
    monkeypatch.setattr(reset_email, "MAX_REQUESTS_PER_IP", 3)
    emails = [UserFactory.create()[0].email for _ in range(3)]
    for email in (emails[0], emails[0], emails[1], emails[2]):
        response = client.post(reverse("password_reset"), {"email": email})
        assert response.status_code == 302
    assert [message.to for message in mail.outbox] == [[emails[0]], [emails[1]]]


@pytest.mark.usefixtures("mail_server")
def test_a_mail_failure_is_logged_and_not_shown(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An error page would tell that the account exists."""

    def fail(*args: object) -> None:
        """Fail as an unreachable server does."""
        raise OSError("no route")

    monkeypatch.setattr(reset_email, "send_mail", fail)
    user, _ = UserFactory.create()
    response = client.post(reverse("password_reset"), {"email": user.email})
    assert response.status_code == 302
    assert f"Could not email a reset link: user_id={user.pk}" in caplog.text
    assert not AccountEvent.objects.filter(kind=AccountEventKind.RESET_EMAILED).exists()
