"""Limit how many accounts one address can create by open sign-up."""

import logging

from django.conf import settings
from django.http import HttpRequest

from accounts.services.client_ip import client_ip
from accounts.services.rate_limit import RateLimit, ip_subject

logger = logging.getLogger(__name__)

# What visitors are counted under when their address cannot be known. They then share
# one limit, because without any limit a script could fill the database.
UNKNOWN_ADDRESS = "unknown"


def take_signup(request: HttpRequest) -> bool:
    """Count one new account and return whether it is within the limit.

    Call it once the form is valid, so that a typing mistake does not count.
    """
    ip = client_ip(request)
    rate_limit = RateLimit(
        scope="sign-up",
        limit=settings.SIGNUP_MAX_PER_IP,
        window_seconds=settings.SIGNUP_WINDOW_SECONDS,
    )
    # Counting first and comparing the total leaves no gap for simultaneous requests.
    allowed = (
        rate_limit.record(UNKNOWN_ADDRESS if ip is None else ip_subject(ip))
        <= rate_limit.limit
    )
    if not allowed:
        logger.warning("Too many sign-ups: ip=%s", ip)
    return allowed
