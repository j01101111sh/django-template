"""Create one-time links for choosing a new password.

Django's token holds a hash of the password and of the last sign-in, so a link stops
working once either changes, and after ``PASSWORD_RESET_TIMEOUT``. Nothing is stored.
"""

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from accounts.models import AccountEventKind, User
from accounts.services.audit_log import record_event


def reset_url(user: AbstractUser) -> str:
    """Return a full address where ``user`` can choose a new password once."""
    path = reverse(
        "password_reset_confirm",
        kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": default_token_generator.make_token(user),
        },
    )
    return f"{settings.APP_BASE_URL}{path}"


def create_link_as_staff(actor: User, target: User, request: HttpRequest) -> str:
    """Return a reset link for ``target`` that ``actor`` may pass on.

    Raises:
        PermissionDenied: If ``actor`` may not change users, or only a superuser may
            reset ``target``. The message can be shown.
    """
    if not (actor.is_staff and actor.has_perm("accounts.change_user")):
        raise PermissionDenied("You may not create reset links.")
    if target.is_superuser and not actor.is_superuser:
        raise PermissionDenied("Only a superuser can reset a superuser's password.")
    if not target.is_active:
        raise PermissionDenied("This account is not active, so it cannot sign in.")
    record_event(
        AccountEventKind.RESET_LINK_CREATED,
        user_id=target.pk,
        actor=actor,
        request=request,
    )
    return reset_url(target)
