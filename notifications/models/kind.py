"""The kinds of notification."""

from django.db import models


class NotificationKind(models.TextChoices):
    """What a notification is about. Each kind has its own switch."""

    PASSWORD_CHANGED = "password_changed", "Your password was changed"  # nosec B105  # a label
    SIGN_IN_LOCKOUT = "sign_in_lockout", "Too many failed sign-ins"


# Kinds that only staff receive, and that only staff see a switch for.
STAFF_KINDS: frozenset[NotificationKind] = frozenset(
    {NotificationKind.SIGN_IN_LOCKOUT},
)
