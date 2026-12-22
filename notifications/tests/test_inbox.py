"""Tests for the inbox, its buttons and the count in the header."""

import pytest
from django.db import connection
from django.http import HttpResponse
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from accounts.models import User
from accounts.tests.factories import UserFactory
from core.services import runtime_settings
from notifications.models import Notification
from notifications.services.inbox import inbox
from notifications.tests.factories import NotificationFactory
from notifications.views.notification_list import PAGE_SIZE

pytestmark = pytest.mark.django_db

INBOX = "/notifications/"
ONE_ACTIONS = ["open", "read", "delete"]


@pytest.fixture
def user(client: Client) -> User:
    """Return a member who is signed in to ``client``."""
    user = UserFactory.create()
    client.force_login(user)
    return user


def act(client: Client, name: str, notification: Notification) -> HttpResponse:
    """Press one of a notification's buttons."""
    return client.post(reverse(f"notifications:{name}", args=[notification.pk]))


def test_visitors_have_to_sign_in(client: Client) -> None:
    """Every page and button sends them to the login page."""
    notification = NotificationFactory.create()
    responses = [
        client.get(INBOX),
        client.post(reverse("notifications:read_all")),
        *(act(client, name, notification) for name in ONE_ACTIONS),
    ]
    for response in responses:
        assert response.status_code == 302
        assert response["Location"].startswith(reverse("login"))
    notification.refresh_from_db()
    assert notification.read_at is None


def test_the_inbox_lists_only_your_own(client: Client, user: User) -> None:
    """The text is escaped, and only a notification with a link can be opened."""
    NotificationFactory.create(recipient=user, title="<b>Mine</b>", body="Details")
    NotificationFactory.create(title="Someone else's")
    page = client.get(INBOX).content.decode()
    assert "&lt;b&gt;Mine&lt;/b&gt;" in page
    assert "Details" in page
    assert "Someone else" not in page
    assert "/open/" not in page
    NotificationFactory.create(recipient=user, link="/blog/")
    assert client.get(INBOX).content.decode().count("/open/") == 1


def test_an_empty_inbox_says_so(client: Client, user: User) -> None:
    """There is nothing to mark as read either."""
    page = client.get(INBOX).content.decode()
    assert "You have no notifications." in page
    assert "Mark All as Read" not in page


@pytest.mark.parametrize("is_staff", [False, True])
@pytest.mark.parametrize("name", ONE_ACTIONS)
def test_nobody_can_touch_another_persons(
    client: Client,
    name: str,
    is_staff: bool,
) -> None:
    """Staff get a 404 too, as if it did not exist."""
    notification = NotificationFactory.create(link="/blog/")
    client.force_login(UserFactory.create(is_staff=is_staff))
    assert act(client, name, notification).status_code == 404
    client.post(reverse("notifications:read_all"))
    notification.refresh_from_db()
    assert notification.read_at is None


def test_opening_marks_as_read_and_follows_the_link(client: Client, user: User) -> None:
    """Without a link it goes back to the inbox. Only a POST changes anything."""
    linked = NotificationFactory.create(recipient=user, link="/blog/")
    plain = NotificationFactory.create(recipient=user)
    url = reverse("notifications:open", args=[linked.pk])
    assert client.get(url).status_code == 405
    assert inbox(user).filter(read_at=None).count() == 2
    assert act(client, "open", linked)["Location"] == "/blog/"
    assert act(client, "open", plain)["Location"] == INBOX
    assert not inbox(user).filter(read_at=None).exists()


def test_marking_as_read_keeps_the_first_time(client: Client, user: User) -> None:
    """Pressing the button in an old tab changes nothing."""
    first, second = NotificationFactory.create_batch(2, recipient=user)
    assert act(client, "read", first)["Location"] == INBOX
    first.refresh_from_db()
    read_at = first.read_at
    assert read_at is not None
    act(client, "read", first)
    client.post(reverse("notifications:read_all"))
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.read_at == read_at
    assert second.read_at is not None


def test_deleting_returns_to_the_same_page(client: Client, user: User) -> None:
    """If that page is gone, the last one is shown."""
    oldest, *_ = NotificationFactory.create_batch(PAGE_SIZE + 1, recipient=user)
    page = client.get(INBOX, {"page": "2"}).content.decode()
    assert oldest.title in page
    assert '<input type="hidden" name="page" value="2" />' in page
    response = client.post(
        reverse("notifications:delete", args=[oldest.pk]),
        {"page": "2"},
        follow=True,
    )
    assert response.redirect_chain == [(f"{INBOX}?page=2", 302)]
    assert "The notification is deleted." in response.content.decode()
    assert response.context["page_obj"].number == 1
    assert inbox(user).count() == PAGE_SIZE


def test_the_header_counts_the_unread(client: Client, user: User) -> None:
    """The number stops at 99, but screen readers get the real one."""
    assert "unread" not in client.get("/").content.decode()
    NotificationFactory.create()
    notifications = NotificationFactory.create_batch(2, recipient=user)
    assert "Notifications, 2 unread" in client.get("/").content.decode()
    act(client, "read", notifications[0])
    assert "Notifications, 1 unread" in client.get("/").content.decode()
    NotificationFactory.create_batch(99, recipient=user)
    page = client.get("/").content.decode()
    assert "Notifications, 100 unread" in page
    assert "99+" in page


def test_the_header_counts_once(client: Client, user: User) -> None:
    """The template uses the number several times, from one query."""
    NotificationFactory.create(recipient=user)
    with CaptureQueriesContext(connection) as queries:
        client.get("/")
    table = Notification._meta.db_table
    assert sum(table in query["sql"] for query in queries) == 1


def test_visitors_have_no_bell(client: Client) -> None:
    """There is no inbox to link to."""
    assert INBOX not in client.get("/").content.decode()


def test_the_feature_can_be_switched_off(client: Client, user: User) -> None:
    """The pages are gone, and so is the bell."""
    runtime_settings.save("FEATURE_NOTIFICATIONS", "false")
    assert client.get(INBOX).status_code == 404
    assert client.get(reverse("notifications:settings")).status_code == 404
    assert INBOX not in client.get("/").content.decode()
