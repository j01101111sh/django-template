"""Email a reset link to someone who asks for one. Works only when mail is set up."""

import logging

from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.core.mail import send_mail
from django.http import HttpRequest
from django.template.loader import render_to_string

from accounts.models import AccountEventKind
from accounts.services.audit_log import record_event
from accounts.services.client_ip import client_ip
from accounts.services.rate_limit import RateLimit, ip_subject
from accounts.services.reset_links import reset_url
from core.services.runtime_settings import resolve_many

logger = logging.getLogger(__name__)

# Per window of LOGIN_FAILURE_WINDOW_SECONDS. Each limit also counts requests that match
# no account.
MAX_REQUESTS_PER_ADDRESS = 3
MAX_REQUESTS_PER_IP = 10


def email_reset_enabled() -> bool:
    """Return whether the site can send mail."""
    return bool(settings.EMAIL_URL)


def _is_allowed(email: str, ip: str | None) -> bool:
    """Count this request and return whether it is within the limits."""
    subjects = [("reset-email", email.casefold(), MAX_REQUESTS_PER_ADDRESS)]
    if ip is not None:
        subjects.append(("reset-ip", ip_subject(ip), MAX_REQUESTS_PER_IP))
    allowed = True
    for scope, subject, limit in subjects:
        rate_limit = RateLimit(
            scope=scope,
            limit=limit,
            window_seconds=settings.LOGIN_FAILURE_WINDOW_SECONDS,
        )
        if rate_limit.is_reached(subject):
            allowed = False
        else:
            rate_limit.record(subject)
    return allowed


def email_reset_links(email: str, request: HttpRequest) -> None:
    """Send a link to every active account that uses ``email``.

    Says nothing about the result, so that the page cannot reveal who has an account.
    """
    if not _is_allowed(email, client_ip(request)):
        logger.warning("Too many password reset requests: ip=%s", client_ip(request))
        return
    site_name = resolve_many(["SITE_NAME"])["SITE_NAME"].value
    # Only accounts with a password: the others sign in some other way.
    for user in PasswordResetForm().get_users(email):
        body = render_to_string(
            "registration/password_reset_email.txt",
            {
                "username": user.get_username(),
                "reset_url": reset_url(user),
                "site_name": site_name,
                "hours": settings.PASSWORD_RESET_TIMEOUT // 3600,
            },
        )
        try:
            send_mail(f"Reset your {site_name} password", body, None, [user.email])
        except Exception:
            logger.exception("Could not email a reset link: user_id=%s", user.pk)
            continue
        record_event(AccountEventKind.RESET_EMAILED, user_id=user.pk, request=request)
