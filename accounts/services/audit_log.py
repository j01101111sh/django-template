"""Write and read the audit log of account events. See docs/accounts.md."""

import logging
from typing import Literal

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest

from accounts.models import AccountEvent, AccountEventKind, User
from accounts.services.client_ip import client_ip

logger = logging.getLogger(__name__)


def record_event(
    kind: AccountEventKind,
    *,
    user_id: int | None,
    request: HttpRequest | None = None,
    actor: AbstractBaseUser | AnonymousUser | None = None,
) -> AccountEvent:
    """Save one event, and log it.

    Args:
        kind: What happened.
        user_id: The account it happened to, or ``None`` if there is none.
        request: The request that caused it, for the address.
        actor: Who caused it. Left out of the event if it is the account itself.
    """
    actor_id = actor.pk if actor is not None and actor.pk != user_id else None
    event = AccountEvent.objects.create(
        kind=kind,
        user_id=user_id,
        actor_id=actor_id,
        ip_address=client_ip(request) if request is not None else None,
    )
    logger.info(
        "Account event: kind=%s user_id=%s actor_id=%s ip=%s",
        kind.value,
        user_id,
        actor_id,
        event.ip_address,
    )
    return event


def account_name(event: AccountEvent, field: Literal["user", "actor"]) -> str:
    """Return how the log names one of an event's accounts, which may be deleted."""
    user_id = event.user_id if field == "user" else event.actor_id
    if user_id is None:
        return "-"
    try:
        user = event.user if field == "user" else event.actor
    except User.DoesNotExist:
        user = None
    return f"Deleted account {user_id}" if user is None else str(user.get_username())
