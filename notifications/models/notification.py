"""One message in one person's inbox."""

from typing import ClassVar, override

from django.conf import settings
from django.db import models

from .kind import NotificationKind


class Notification(models.Model):
    """Create it with ``notifications.services.notify``, never directly."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="+",
    )
    kind = models.CharField(max_length=40, choices=NotificationKind)
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    link = models.CharField(
        max_length=500,
        blank=True,
        help_text="A path on this site.",
    )
    dedupe_key = models.CharField(
        max_length=200,
        blank=True,
        help_text="A person has at most one notification with the same key.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Newest first."""

        ordering: ClassVar[list[str]] = ["-pk"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["recipient", "dedupe_key"],
                condition=~models.Q(dedupe_key=""),
                name="notification_once_per_key",
            ),
        ]

    @override
    def __str__(self) -> str:
        """Return the kind and whose it is, but not what it says."""
        return f"{self.get_kind_display()} (account {self.recipient_id})"
