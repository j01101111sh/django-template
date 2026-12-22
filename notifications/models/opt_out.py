"""A kind of notification that someone switched off."""

from typing import ClassVar, override

from django.conf import settings
from django.db import models

from .kind import NotificationKind


class NotificationOptOut(models.Model):
    """While this row exists, ``user`` gets no notifications of ``kind``."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="+",
    )
    kind = models.CharField(max_length=40, choices=NotificationKind)

    class Meta:
        """One row per person and kind."""

        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["user", "kind"],
                name="notification_opt_out_once",
            ),
        ]

    @override
    def __str__(self) -> str:
        """Return the kind and whose choice it is."""
        return f"{self.get_kind_display()} off (account {self.user_id})"
