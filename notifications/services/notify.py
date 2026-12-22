"""Send notifications. See docs/notifications.md."""

from collections.abc import Iterable
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from accounts.models import User
from core.services import features
from notifications.models import (
    STAFF_KINDS,
    Notification,
    NotificationKind,
    NotificationOptOut,
)


def notify(
    user: User,
    kind: NotificationKind,
    *,
    title: str,
    body: str = "",
    link: str = "",
    dedupe_key: str = "",
) -> None:
    """Put a notification in ``user``'s inbox.

    Call it in the same ``transaction.atomic`` block as the change it is about, so that
    both are saved or neither is. Nothing is saved while the feature is off, for an
    inactive account, for a kind that the person switched off, or for a staff kind if
    they are not staff.

    Args:
        user: Who gets it.
        kind: What it is about.
        title: One line of plain text. A longer one is cut off.
        body: More plain text.
        link: A path on this site, such as from ``reverse``.
        dedupe_key: Skips the notification if ``user`` still has one with this key.

    Raises:
        ValueError: If ``link`` leads to another site.
    """
    _send([user], kind, title=title, body=body, link=link, dedupe_key=dedupe_key)


def notify_staff(
    kind: NotificationKind,
    *,
    title: str,
    body: str = "",
    link: str = "",
    dedupe_key: str = "",
) -> None:
    """Put a notification in the inbox of every active member of staff, as ``notify``."""
    staff = User.objects.filter(is_staff=True, is_active=True)
    _send(staff, kind, title=title, body=body, link=link, dedupe_key=dedupe_key)


def _send(
    users: Iterable[User],
    kind: NotificationKind,
    *,
    title: str,
    body: str,
    link: str,
    dedupe_key: str,
) -> None:
    """Save one notification for each of ``users`` who should get it."""
    if link and not (
        link.startswith("/")
        and url_has_allowed_host_and_scheme(link, allowed_hosts=None)
    ):
        raise ValueError("A notification can only link to a path on this site.")
    if not features.is_enabled("notifications"):
        return
    opted_out = set(
        NotificationOptOut.objects.filter(kind=kind).values_list("user_id", flat=True),
    )
    recipients = [
        user
        for user in users
        if user.is_active
        and (user.is_staff or kind not in STAFF_KINDS)
        and user.pk not in opted_out
    ]
    max_length = Notification._meta.get_field("title").max_length
    with transaction.atomic():
        # The database skips a repeated key, also when two requests send it at once.
        Notification.objects.bulk_create(
            [
                Notification(
                    recipient=user,
                    kind=kind,
                    title=title[:max_length],
                    body=body,
                    link=link,
                    dedupe_key=dedupe_key,
                )
                for user in recipients
            ],
            ignore_conflicts=True,
        )
        for user in recipients:
            _delete_old(user)


def _delete_old(user: User) -> None:
    """Delete what is too old or too much in one inbox, read or not.

    Nothing runs on a schedule, so each new notification makes room for itself.
    """
    inbox = Notification.objects.filter(recipient=user)
    if settings.NOTIFICATION_MAX_AGE_DAYS > 0:
        oldest = timezone.now() - timedelta(days=settings.NOTIFICATION_MAX_AGE_DAYS)
        inbox.filter(created_at__lt=oldest).delete()
    limit = settings.NOTIFICATION_MAX_PER_USER
    if limit > 0:
        first_extra = inbox.order_by("-pk").values_list("pk", flat=True)[
            limit : limit + 1
        ]
        for pk in first_extra:
            inbox.filter(pk__lte=pk).delete()
