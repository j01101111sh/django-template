"""Tests for deleting your own account."""

import pytest
from django.test import Client
from django.urls import reverse

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.tests.factories import UserFactory
from blog.models import Post

pytestmark = pytest.mark.django_db


def submit(client: Client, password: str) -> str:
    """Submit the page and return what the visitor sees next."""
    response = client.post(
        reverse("account_delete"),
        {"password": password},
        follow=True,
    )
    return response.content.decode()


def test_it_needs_a_login(client: Client) -> None:
    """A visitor is sent to the login page."""
    url = reverse("account_delete")
    assert client.get(url).headers["Location"] == f"{reverse('login')}?next={url}"


def test_a_member_deletes_their_account(client: Client) -> None:
    """The account and its session end, and the log keeps the event."""
    user, password = UserFactory.create()
    client.force_login(user)
    assert "cannot be undone" in client.get(reverse("account_delete")).content.decode()
    assert "Your account has been deleted." in submit(client, password)
    assert not User.objects.filter(pk=user.pk).exists()
    assert "_auth_user_id" not in client.session
    latest = AccountEvent.objects.filter(user_id=user.pk).first()
    assert latest is not None
    assert latest.kind == AccountEventKind.DELETED
    assert not AccountEvent.objects.filter(kind=AccountEventKind.SIGNED_OUT).exists()


def test_a_wrong_password_deletes_nothing(client: Client) -> None:
    """An unattended browser is not enough."""
    user, password = UserFactory.create()
    client.force_login(user)
    assert "That is not your password." in submit(client, f"{password}x")
    assert User.objects.filter(pk=user.pk).exists()


def test_the_only_superuser_has_to_stay(client: Client) -> None:
    """The site keeps someone who can administer it."""
    user, password = UserFactory.create(is_superuser=True)
    client.force_login(user)
    assert "You are the only administrator." in submit(client, password)
    assert User.objects.filter(pk=user.pk).exists()
    UserFactory.create(is_superuser=True)
    assert "Your account has been deleted." in submit(client, password)


def test_an_author_has_to_stay(client: Client) -> None:
    """Published posts do not disappear with their author."""
    user, password = UserFactory.create(is_staff=True)
    Post.objects.create(title="News", slug="news", content="Text", author=user)
    client.force_login(user)
    assert "owns content that stays" in submit(client, password)
    assert User.objects.filter(pk=user.pk).exists()
    assert not AccountEvent.objects.filter(kind=AccountEventKind.DELETED).exists()
