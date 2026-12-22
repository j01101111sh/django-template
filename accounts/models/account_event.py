"""The audit log of what happens to accounts."""

from typing import ClassVar, override

from django.conf import settings
from django.db import models


class AccountEventKind(models.TextChoices):
    """What happened."""

    CREATED = "created", "Account created"
    SIGNED_IN = "signed_in", "Signed in"
    SIGNED_OUT = "signed_out", "Signed out"
    SIGN_IN_FAILED = "sign_in_failed", "Sign-in failed"
    LOCKED_OUT = "locked_out", "Locked out"
    PASSWORD_CHANGED = "password_changed", "Password changed"  # nosec B105  # a label
    RESET_LINK_CREATED = "reset_link_created", "Reset link created"
    RESET_EMAILED = "reset_emailed", "Reset link emailed"
    PASSWORD_RESET = "password_reset", "Password reset"  # nosec B105  # a label
    DELETED = "deleted", "Account deleted"
    INVITE_CREATED = "invite_created", "Invite created"
    INVITE_REVOKED = "invite_revoked", "Invite revoked"


class AccountEvent(models.Model):
    """One event. Write it with ``accounts.services.audit_log.record_event``.

    The two account columns have no database constraint and nothing happens to them
    when an account is deleted, so its events keep its number. Reading ``user`` on such
    an event raises ``DoesNotExist``; ``accounts.services.audit_log`` names it instead.
    """

    occurred_at = models.DateTimeField(auto_now_add=True, db_index=True)
    kind = models.CharField(max_length=30, choices=AccountEventKind)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_constraint=False,
        null=True,
        related_name="+",
        help_text="Whose account it is. Empty if the event is not about one.",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_constraint=False,
        null=True,
        related_name="+",
        help_text="Who did it, if it was someone else.",
    )
    ip_address = models.GenericIPAddressField(null=True)

    class Meta:
        """Newest events first."""

        ordering: ClassVar[list[str]] = ["-occurred_at", "-pk"]

    @override
    def __str__(self) -> str:
        """Return what happened, and to which account."""
        return f"{self.get_kind_display()} (account {self.user_id})"
