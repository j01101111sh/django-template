"""An invite link, with which people can create an account."""

from typing import ClassVar, override

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Invite(models.Model):
    """One link. ``accounts.services.invites`` creates, redeems and revokes it.

    Only a hash of the token is saved, so the link cannot be shown again.
    """

    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    note = models.CharField(
        max_length=200,
        blank=True,
        help_text="Who it is for. Only staff see this.",
    )
    max_uses = models.PositiveIntegerField(
        "accounts",
        default=1,
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="How many accounts the link can create. Empty for no limit.",
    )
    use_count = models.PositiveIntegerField("used", default=0, editable=False)
    created_at = models.DateTimeField("created", auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="+",
    )
    expires_at = models.DateTimeField("expires", editable=False)
    revoked_at = models.DateTimeField("revoked", null=True, blank=True, editable=False)

    class Meta:
        """Newest invites first."""

        ordering: ClassVar[list[str]] = ["-created_at", "-pk"]

    @override
    def __str__(self) -> str:
        """Return the number and the note, never anything that opens the link."""
        return f"Invite {self.pk}" + (f" ({self.note})" if self.note else "")
