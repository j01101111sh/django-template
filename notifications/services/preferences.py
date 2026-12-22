"""Which kinds of notification someone gets."""

from collections.abc import Collection

from django.db import transaction

from accounts.models import User
from notifications.models import STAFF_KINDS, NotificationKind, NotificationOptOut


def kinds_for(user: User) -> list[NotificationKind]:
    """Return the kinds that ``user`` can get, in display order."""
    return [
        kind for kind in NotificationKind if user.is_staff or kind not in STAFF_KINDS
    ]


def enabled_kinds(user: User) -> set[NotificationKind]:
    """Return the kinds that ``user`` gets. Every kind is on until switched off."""
    off = set(
        NotificationOptOut.objects.filter(user=user).values_list("kind", flat=True),
    )
    return {kind for kind in kinds_for(user) if kind.value not in off}


@transaction.atomic
def save_enabled_kinds(user: User, enabled: Collection[NotificationKind]) -> None:
    """Switch on ``enabled`` and switch off the other kinds that ``user`` can get."""
    kinds = kinds_for(user)
    NotificationOptOut.objects.filter(user=user, kind__in=kinds).delete()
    NotificationOptOut.objects.bulk_create(
        [
            NotificationOptOut(user=user, kind=kind)
            for kind in kinds
            if kind not in enabled
        ],
        ignore_conflicts=True,
    )
