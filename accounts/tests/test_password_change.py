"""Tests for changing your own password."""

import secrets

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory

pytestmark = pytest.mark.django_db


def test_it_needs_a_login(client: Client) -> None:
    """A visitor is sent to the login page."""
    url = reverse("password_change")
    assert client.get(url).headers["Location"] == f"{reverse('login')}?next={url}"


def test_a_change_keeps_this_session_and_ends_the_others(client: Client) -> None:
    """Whoever else is logged in to the account is logged out."""
    user = UserFactory.create()
    other = Client()
    client.force_login(user)
    other.force_login(user)
    url = reverse("password_change")
    assert "Change Password - " in client.get(url).content.decode()

    new = secrets.token_urlsafe(16)
    response = client.post(
        url,
        {"old_password": DEFAULT_PASSWORD, "new_password1": new, "new_password2": new},
        follow=True,
    )
    assert response.redirect_chain == [(reverse("profile_edit"), 302)]
    assert "Your password has been changed." in response.content.decode()
    user.refresh_from_db()
    assert user.check_password(new)
    assert other.get(reverse("profile_edit")).status_code == 302
    event = AccountEvent.objects.filter(kind=AccountEventKind.PASSWORD_CHANGED).get()
    assert (event.user_id, event.actor_id) == (user.pk, None)


def test_a_wrong_old_password_changes_nothing(client: Client) -> None:
    """The page shows the error, and nothing is recorded."""
    user = UserFactory.create()
    client.force_login(user)
    new = secrets.token_urlsafe(16)
    response = client.post(
        reverse("password_change"),
        {"old_password": new, "new_password1": new, "new_password2": new},
    )
    assert response.status_code == 200
    user.refresh_from_db()
    assert user.check_password(DEFAULT_PASSWORD)
    assert not AccountEvent.objects.filter(
        kind=AccountEventKind.PASSWORD_CHANGED,
    ).exists()
