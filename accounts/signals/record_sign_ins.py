"""Signal receivers that count failed sign-ins and record account events."""

from collections.abc import Mapping

from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.db import transaction
from django.dispatch import receiver
from django.http import HttpRequest

from accounts.models import AccountEventKind, User
from accounts.services.account_notices import tell_staff_of_lockout
from accounts.services.audit_log import record_event
from accounts.services.client_ip import client_ip
from accounts.services.login_throttle import (
    clear_failures,
    is_locked_out,
    record_failure,
)


@receiver(user_logged_in)
def record_sign_in(
    sender: object,
    request: HttpRequest | None,
    user: User,
    **kwargs: object,
) -> None:
    """Record a sign-in, and forget the failures before it."""
    clear_failures(user.get_username())
    record_event(AccountEventKind.SIGNED_IN, user_id=user.pk, request=request)


@receiver(user_logged_out)
def record_sign_out(
    sender: object,
    request: HttpRequest | None,
    user: User | None,
    **kwargs: object,
) -> None:
    """Record a sign-out, unless the session had ended or the account is gone."""
    if user is not None and User.objects.filter(pk=user.pk).exists():
        record_event(AccountEventKind.SIGNED_OUT, user_id=user.pk, request=request)


@receiver(user_login_failed)
def record_failed_sign_in(
    sender: object,
    credentials: Mapping[str, object],
    request: HttpRequest | None = None,
    **kwargs: object,
) -> None:
    """Count and record a failure, unless a lockout already refused it.

    The typed username is not kept: people type passwords there by mistake.
    """
    username = str(credentials.get(User.USERNAME_FIELD) or "")
    ip = client_ip(request) if request is not None else None
    if is_locked_out(username=username, ip=ip):
        return
    user_id = (
        User.objects.filter(username=username).values_list("pk", flat=True).first()
    )
    record_event(AccountEventKind.SIGN_IN_FAILED, user_id=user_id, request=request)
    if record_failure(username=username, ip=ip):
        with transaction.atomic():
            record_event(AccountEventKind.LOCKED_OUT, user_id=user_id, request=request)
            tell_staff_of_lockout()
