"""Tests for the notifications about accounts."""

import secrets
from collections.abc import Callable
from datetime import timedelta

import pytest
import time_machine
from django.test import Client
from django.urls import reverse
from pytest_django import Settings

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.services import account_notices
from accounts.services.reset_links import reset_url
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory
from notifications.models import Notification, NotificationKind
from notifications.services.inbox import inbox

pytestmark = pytest.mark.django_db


def change_own_password(client: Client, user: User) -> None:
    """Change the password on the site."""
    client.force_login(user)
    new = secrets.token_urlsafe(16)
    client.post(
        reverse("password_change"),
        {"old_password": DEFAULT_PASSWORD, "new_password1": new, "new_password2": new},
    )


def reset_password(client: Client, user: User) -> None:
    """Choose a new password with a reset link."""
    form = client.get(reset_url(user), follow=True)
    new = secrets.token_urlsafe(16)
    client.post(
        form.redirect_chain[-1][0],
        {"new_password1": new, "new_password2": new},
    )


def change_in_admin(client: Client, user: User) -> None:
    """Change the password as a superuser."""
    client.force_login(UserFactory.create(is_staff=True, is_superuser=True))
    new = secrets.token_urlsafe(16)
    client.post(
        reverse("admin:auth_user_password_change", args=[user.pk]),
        {"password1": new, "password2": new},
    )


type Change = Callable[[Client, User], None]

CHANGES: list[Change] = [change_own_password, reset_password, change_in_admin]


@pytest.mark.parametrize("change", CHANGES)
def test_a_new_password_is_reported_to_its_owner(
    client: Client,
    change: Change,
) -> None:
    """Whoever changed it, and only to the owner."""
    user = UserFactory.create()
    change(client, user)
    user.refresh_from_db()
    assert not user.check_password(DEFAULT_PASSWORD)
    notification = Notification.objects.get()
    assert notification.recipient == user
    assert notification.kind == NotificationKind.PASSWORD_CHANGED


@pytest.mark.parametrize("change", CHANGES)
def test_the_password_and_its_notification_are_saved_together(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
    change: Change,
) -> None:
    """If the notification cannot be saved, the old password stays."""

    def fail(*args: object, **kwargs: object) -> None:
        """Stand in for a database error."""
        raise RuntimeError("no notification")

    monkeypatch.setattr(account_notices, "notify", fail)
    user = UserFactory.create()
    with pytest.raises(RuntimeError, match="no notification"):
        change(client, user)
    user.refresh_from_db()
    assert user.check_password(DEFAULT_PASSWORD)
    assert not AccountEvent.objects.filter(
        user=user,
        kind__in=[AccountEventKind.PASSWORD_CHANGED, AccountEventKind.PASSWORD_RESET],
    ).exists()


def test_lockouts_are_reported_to_staff_once_an_hour(
    client: Client,
    settings: Settings,
    clock: time_machine.Traveller,
) -> None:
    """An attacker cannot fill the inbox, and the link lists every lockout."""
    settings.LOGIN_MAX_FAILURES_PER_USERNAME = 1
    staff = UserFactory.create(is_staff=True, is_superuser=True)
    member = UserFactory.create()

    def lock_out(username: str) -> None:
        """Fail to sign in once, which is enough."""
        client.post(
            reverse("login"),
            {"username": username, "password": secrets.token_urlsafe(16)},
        )

    lock_out(member.username)
    lock_out("nobody")
    assert AccountEvent.objects.filter(kind=AccountEventKind.LOCKED_OUT).count() == 2
    notification = Notification.objects.get()
    assert notification.recipient == staff
    assert member.username not in notification.title + notification.body
    clock.shift(timedelta(hours=1))
    lock_out("somebody")
    assert inbox(staff).count() == 2

    client.force_login(staff)
    page = client.get(notification.link)
    assert page.status_code == 200
    assert page.context["cl"].result_count == 3
