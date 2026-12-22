"""Delete an account at its owner's request."""

from django.db import transaction
from django.db.models import ProtectedError, RestrictedError
from django.http import HttpRequest

from accounts.models import AccountEventKind, User
from accounts.services.audit_log import record_event


class AccountDeletionError(Exception):
    """The account has to stay. The message says why, and can be shown."""


def delete_account(user: User, request: HttpRequest) -> None:
    """Delete ``user`` for good, with everything that cascades from it.

    Raises:
        AccountDeletionError: If nobody could administer the site afterwards, or if
            the account owns something that a model protects, such as a post.
    """
    user_id = user.pk
    with transaction.atomic():
        # Locks every superuser, so that two of them cannot leave at the same moment.
        superusers = list(
            User.objects.select_for_update()
            .filter(is_superuser=True, is_active=True)
            .order_by("pk")
            .values_list("pk", flat=True),
        )
        if superusers == [user_id]:
            raise AccountDeletionError(
                "You are the only administrator. Make someone else a superuser first.",
            )
        try:
            user.delete()
        except ProtectedError, RestrictedError:
            raise AccountDeletionError(
                "This account owns content that stays on the site, such as "
                "announcements. Ask an administrator to give it a new owner first.",
            ) from None
        record_event(AccountEventKind.DELETED, user_id=user_id, request=request)
