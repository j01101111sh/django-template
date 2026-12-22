"""Limit failed sign-ins per username and per IP address. See docs/accounts.md."""

from django.conf import settings

from accounts.services.rate_limit import RateLimit, ip_subject


def _username_limit() -> RateLimit:
    """Return the limit per username."""
    return RateLimit(
        scope="sign-in-username",
        limit=settings.LOGIN_MAX_FAILURES_PER_USERNAME,
        window_seconds=settings.LOGIN_FAILURE_WINDOW_SECONDS,
    )


def _ip_limit() -> RateLimit:
    """Return the limit per address."""
    return RateLimit(
        scope="sign-in-ip",
        limit=settings.LOGIN_MAX_FAILURES_PER_IP,
        window_seconds=settings.LOGIN_FAILURE_WINDOW_SECONDS,
    )


def _username_subject(username: str) -> str:
    """Return what a username is counted under, whatever its capitals."""
    return username.strip().casefold()


def is_locked_out(*, username: str, ip: str | None) -> bool:
    """Return whether a sign-in must be refused without checking its password.

    Usernames are counted whether or not they exist, so a lockout tells nothing.
    """
    if _username_limit().is_reached(_username_subject(username)):
        return True
    return ip is not None and _ip_limit().is_reached(ip_subject(ip))


def record_failure(*, username: str, ip: str | None) -> bool:
    """Count a failed sign-in. Return whether it started a lockout."""
    username_limit, ip_limit = _username_limit(), _ip_limit()
    locked = username_limit.record(_username_subject(username)) == username_limit.limit
    if ip is not None:
        locked |= ip_limit.record(ip_subject(ip)) == ip_limit.limit
    return locked


def clear_failures(username: str) -> None:
    """Forget a username's failures, after a sign-in or a new password.

    Those of the address stay. Otherwise someone with one account could keep guessing
    at others by signing in to it now and then.
    """
    _username_limit().clear(_username_subject(username))
