"""Read and change someone's own notifications.

Every function takes the person and looks only at their notifications, so nobody can
reach another person's, staff included.
"""

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser
from django.db.models import QuerySet
from django.utils import timezone

from notifications.models import Notification

type Member = AbstractBaseUser | AnonymousUser


def inbox(user: Member) -> QuerySet[Notification]:
    """Return ``user``'s notifications, newest first."""
    return Notification.objects.filter(recipient_id=user.pk)


def unread_count(user: Member) -> int:
    """Return how many of ``user``'s notifications are unread."""
    return inbox(user).filter(read_at=None).count()


def mark_read(user: Member, pk: int) -> Notification | None:
    """Mark one notification as read. Return it, or ``None`` if ``user`` has none."""
    inbox(user).filter(pk=pk, read_at=None).update(read_at=timezone.now())
    return inbox(user).filter(pk=pk).first()


def mark_all_read(user: Member) -> int:
    """Mark all of ``user``'s notifications as read, and return how many were not."""
    return inbox(user).filter(read_at=None).update(read_at=timezone.now())


def delete_notification(user: Member, pk: int) -> bool:
    """Delete one notification. Return whether ``user`` had it."""
    deleted, _ = inbox(user).filter(pk=pk).delete()
    return deleted > 0
