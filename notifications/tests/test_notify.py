"""Tests for sending notifications."""

from datetime import timedelta

import pytest
import time_machine
from django.db import transaction
from pytest_django import Settings

from accounts.models import User
from accounts.tests.factories import UserFactory
from core.services import runtime_settings
from notifications.models import Notification, NotificationKind
from notifications.services.inbox import inbox
from notifications.services.notify import notify, notify_staff
from notifications.tests.factories import (
    NotificationFactory,
    NotificationOptOutFactory,
)

pytestmark = pytest.mark.django_db

MEMBER_KIND = NotificationKind.PASSWORD_CHANGED
STAFF_KIND = NotificationKind.SIGN_IN_LOCKOUT


def titles(user: User) -> list[str]:
    """Return the titles in an inbox, newest first."""
    return [notification.title for notification in inbox(user)]


def test_a_notification_holds_what_was_sent() -> None:
    """It starts unread, and its name in the admin or a log does not quote it."""
    user = UserFactory.create()
    notify(user, MEMBER_KIND, title="Hello", body="More", link="/blog/?page=2")
    saved = Notification.objects.get()
    assert (saved.recipient, saved.kind, saved.title) == (user, MEMBER_KIND, "Hello")
    assert (saved.body, saved.link, saved.read_at) == ("More", "/blog/?page=2", None)
    assert str(saved) == f"Your password was changed (account {user.pk})"


def test_a_long_title_is_cut_off() -> None:
    """PostgreSQL would refuse it."""
    user = UserFactory.create()
    notify(user, MEMBER_KIND, title="x" * 300)
    assert titles(user) == ["x" * 200]


@pytest.mark.parametrize(
    "link",
    [
        "https://example.com/",
        "//example.com/",
        "/\\example.com",
        "blog/",
        "javascript:x",
    ],
)
def test_a_link_to_another_site_is_refused(link: str) -> None:
    """Opening a notification can never leave the site."""
    with pytest.raises(ValueError, match="path on this site"):
        notify(UserFactory.create(), MEMBER_KIND, title="Hello", link=link)


def test_people_who_should_not_get_one_do_not() -> None:
    """That is inactive accounts, opted-out people and members, for a staff kind."""
    inactive = UserFactory.create(is_active=False)
    opted_out = NotificationOptOutFactory.create()
    assert str(opted_out) == (
        f"Your password was changed off (account {opted_out.user_id})"
    )
    notify(inactive, MEMBER_KIND, title="Hello")
    notify(opted_out.user, MEMBER_KIND, title="Hello")
    notify(UserFactory.create(), STAFF_KIND, title="Hello")
    assert not Notification.objects.exists()


def test_staff_all_get_a_staff_notification() -> None:
    """Except those who left, or who switched the kind off."""
    staff = UserFactory.create_batch(2, is_staff=True)
    UserFactory.create()
    UserFactory.create(is_staff=True, is_active=False)
    NotificationOptOutFactory.create(
        user=UserFactory.create(is_staff=True),
        kind=STAFF_KIND,
    )
    notify_staff(STAFF_KIND, title="Alert")
    recipients = Notification.objects.values_list("recipient_id", flat=True)
    assert sorted(recipients) == sorted(user.pk for user in staff)


def test_a_key_limits_a_repeated_event_to_one_for_each_person() -> None:
    """Without a key every event counts, and a deleted notification frees its key."""
    user, other = UserFactory.create_batch(2)
    for title in ("First", "Second"):
        notify(user, MEMBER_KIND, title=title, dedupe_key="disk-full")
    notify(other, MEMBER_KIND, title="Theirs", dedupe_key="disk-full")
    assert (titles(user), titles(other)) == (["First"], ["Theirs"])
    for title in ("Third", "Fourth"):
        notify(user, MEMBER_KIND, title=title)
    assert titles(user) == ["Fourth", "Third", "First"]
    inbox(user).delete()
    notify(user, MEMBER_KIND, title="Again", dedupe_key="disk-full")
    assert titles(user) == ["Again"]


def test_a_rolled_back_change_leaves_no_notification() -> None:
    """It is saved in the caller's transaction."""
    user = UserFactory.create()
    with transaction.atomic():
        notify(user, MEMBER_KIND, title="Hello")
        assert titles(user) == ["Hello"]
        transaction.set_rollback(True)
    assert titles(user) == []


def test_a_new_notification_deletes_that_persons_old_ones(
    settings: Settings,
    clock: time_machine.Traveller,
) -> None:
    """Age alone counts, read or not. Other people's stay until they get one."""
    settings.NOTIFICATION_MAX_AGE_DAYS = 30
    user, other = UserFactory.create_batch(2)
    NotificationFactory.create(recipient=user)
    NotificationFactory.create(recipient=other, title="Theirs")
    clock.shift(timedelta(days=1))
    NotificationFactory.create(recipient=user, title="Recent")
    clock.shift(timedelta(days=30))
    notify(user, MEMBER_KIND, title="New")
    assert (titles(user), titles(other)) == (["New", "Recent"], ["Theirs"])


def test_a_new_notification_replaces_the_oldest_past_the_limit(
    settings: Settings,
) -> None:
    """The number kept includes the new one."""
    settings.NOTIFICATION_MAX_PER_USER = 2
    user, other = UserFactory.create_batch(2)
    NotificationFactory.create_batch(3, recipient=user)
    NotificationFactory.create_batch(3, recipient=other)
    notify(user, MEMBER_KIND, title="Second")
    notify(user, MEMBER_KIND, title="Third")
    assert titles(user) == ["Third", "Second"]
    assert len(titles(other)) == 3


def test_zero_keeps_everything(
    settings: Settings,
    clock: time_machine.Traveller,
) -> None:
    """Both limits can be turned off."""
    settings.NOTIFICATION_MAX_AGE_DAYS = 0
    settings.NOTIFICATION_MAX_PER_USER = 0
    user = UserFactory.create()
    NotificationFactory.create(recipient=user)
    clock.shift(timedelta(days=4000))
    notify(user, MEMBER_KIND, title="New")
    assert len(titles(user)) == 2


def test_nothing_is_sent_while_the_feature_is_off() -> None:
    """Existing notifications stay."""
    user = NotificationFactory.create(title="Old").recipient
    runtime_settings.save("FEATURE_NOTIFICATIONS", "false")
    notify(user, MEMBER_KIND, title="New")
    assert titles(user) == ["Old"]
