"""Create, redeem and revoke invite links. See docs/accounts.md."""

import logging
from datetime import timedelta
from enum import StrEnum

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import F, Q, QuerySet
from django.http import HttpRequest
from django.urls import reverse
from django.utils import timezone

from accounts.models import AccountEventKind, Invite, User
from accounts.services.audit_log import record_event
from accounts.services.link_tokens import hash_token, new_token

logger = logging.getLogger(__name__)


class InvalidInviteError(Exception):
    """The link is unknown, expired, revoked or used up."""


class InviteStatus(StrEnum):
    """Whether an invite works, and if not, why."""

    ACTIVE = "Active"
    USED_UP = "Used up"
    EXPIRED = "Expired"
    REVOKED = "Revoked"


def can_create_invites(user: User) -> bool:
    """Return whether ``user`` may create invites."""
    return user.is_staff and user.has_perm("accounts.add_invite")


def can_revoke_invites(user: User) -> bool:
    """Return whether ``user`` may revoke invites, their own or anyone's."""
    return user.is_staff and user.has_perm("accounts.change_invite")


def issue_invite(
    invite: Invite,
    *,
    actor: User,
    lifetime: timedelta,
    request: HttpRequest,
) -> str:
    """Save ``invite``, a new one, and return its link. It cannot be read again.

    Raises:
        PermissionDenied: If ``actor`` may not create invites.
    """
    if not can_create_invites(actor):
        raise PermissionDenied("You may not create invites.")
    token = new_token()
    invite.token_hash = hash_token(token)
    invite.created_by = actor
    invite.expires_at = timezone.now() + lifetime
    with transaction.atomic():
        invite.save()
        record_event(
            AccountEventKind.INVITE_CREATED,
            user_id=None,
            actor=actor,
            request=request,
        )
    logger.info("Invite created: invite_id=%s", invite.pk)
    return f"{settings.APP_BASE_URL}{reverse('invite', kwargs={'token': token})}"


def revoke_invites(
    invites: QuerySet[Invite],
    *,
    actor: User,
    request: HttpRequest,
) -> int:
    """Stop the links of ``invites`` from working, and return how many did.

    Accounts created with them stay.

    Raises:
        PermissionDenied: If ``actor`` may not revoke invites.
    """
    if not can_revoke_invites(actor):
        raise PermissionDenied("You may not revoke invites.")
    revoked = 0
    with transaction.atomic():
        for pk in invites.values_list("pk", flat=True):
            changed = Invite.objects.filter(pk=pk, revoked_at=None).update(
                revoked_at=timezone.now(),
            )
            if changed:
                revoked += 1
                record_event(
                    AccountEventKind.INVITE_REVOKED,
                    user_id=None,
                    actor=actor,
                    request=request,
                )
                logger.info("Invite revoked: invite_id=%s", pk)
    return revoked


def invite_status(invite: Invite) -> InviteStatus:
    """Return whether ``invite`` works now. ``_usable`` asks the database the same."""
    if invite.revoked_at is not None:
        return InviteStatus.REVOKED
    if invite.max_uses is not None and invite.use_count >= invite.max_uses:
        return InviteStatus.USED_UP
    if invite.expires_at <= timezone.now():
        return InviteStatus.EXPIRED
    return InviteStatus.ACTIVE


def _usable(token: str) -> QuerySet[Invite]:
    """Return the invite that ``token`` opens, if it works now."""
    return Invite.objects.filter(
        Q(max_uses=None) | Q(use_count__lt=F("max_uses")),
        token_hash=hash_token(token),
        revoked_at=None,
        expires_at__gt=timezone.now(),
    )


def invite_works(token: str) -> bool:
    """Return whether the link with ``token`` can create an account now."""
    return _usable(token).exists()


@transaction.atomic
def redeem_invite(token: str, user: User) -> None:
    """Save ``user``, a new account, and count one use of the invite.

    Raises:
        InvalidInviteError: If the link does not work any more.
    """
    # One statement checks and counts, so two people cannot both take the last use.
    if not _usable(token).update(use_count=F("use_count") + 1):
        raise InvalidInviteError
    user.save()
    invite_id = Invite.objects.values_list("pk", flat=True).get(
        token_hash=hash_token(token),
    )
    logger.info("Invite used: invite_id=%s user_id=%s", invite_id, user.pk)
