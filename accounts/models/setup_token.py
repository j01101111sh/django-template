"""The token in the link that creates the first administrator."""

from typing import override

from django.db import models


class SetupToken(models.Model):
    """The current link. ``accounts.services.first_admin`` keeps at most one.

    Only a hash of the token is saved.
    """

    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()

    @override
    def __str__(self) -> str:
        """Return when the link expires."""
        return f"Setup link until {self.expires_at:%Y-%m-%d %H:%M} UTC"
