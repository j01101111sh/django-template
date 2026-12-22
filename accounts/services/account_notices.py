"""Notifications about accounts. Call each beside the change that it is about."""

from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountEventKind, User
from notifications.models import NotificationKind
from notifications.services.notify import notify, notify_staff


def tell_password_changed(user: User) -> None:
    """Tell ``user`` about a new password, in case someone else chose it."""
    notify(
        user,
        NotificationKind.PASSWORD_CHANGED,
        title="Your password was changed",
        body="If you did not expect this, tell the people who run this site.",
    )


def tell_staff_of_lockout() -> None:
    """Tell staff that sign-ins are being refused, at most once in each clock hour.

    An attacker can cause any number of lockouts, and each would push something else
    out of the inbox. The audit log has them all.
    """
    events = reverse("admin:accounts_accountevent_changelist")
    notify_staff(
        NotificationKind.SIGN_IN_LOCKOUT,
        title="Sign-ins were blocked after too many failures",
        body="Someone may be guessing passwords. The account events list every "
        "lockout. There is at most one of these notifications an hour.",
        link=f"{events}?kind__exact={AccountEventKind.LOCKED_OUT.value}",
        dedupe_key=f"sign-in-lockout:{timezone.now():%Y-%m-%dT%H}",
    )
