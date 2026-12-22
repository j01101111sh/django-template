"""Validate the security settings that a project may choose. See docs/security.md."""

import re

from django.core.exceptions import ImproperlyConfigured

DEFAULT_ADMIN_URL = "admin/"
_ADMIN_URL = re.compile(r"[A-Za-z0-9_-]+(/[A-Za-z0-9_-]+)*")


def parse_admin_url(raw: str) -> str:
    """Return the admin's path with one final slash and none in front.

    Raises:
        ValueError: If ``raw`` holds characters that a URL pattern would not match.
    """
    path = raw.strip().strip("/")
    if not _ADMIN_URL.fullmatch(path):
        raise ValueError(
            "use letters, digits, hyphens and underscores, such as staff-7f3k/",
        )
    return f"{path}/"


def parse_header_name(raw: str) -> str:
    """Return the name of an HTTP header.

    Raises:
        ValueError: If ``raw`` is not one, for example because it holds an address.
    """
    name = raw.strip()
    if not re.fullmatch(r"[A-Za-z0-9-]+", name):
        raise ValueError("use the name of a header, such as X-Forwarded-For")
    return name


def check_https_options(
    *,
    https: bool,
    hsts_seconds: int,
    hsts_include_subdomains: bool,
    hsts_preload: bool,
    ssl_redirect: bool,
) -> None:
    """Stop at startup if the HTTPS options contradict each other.

    Raises:
        ImproperlyConfigured: Naming the variable to change.
    """
    if hsts_seconds < 0:
        raise ImproperlyConfigured("SECURE_HSTS_SECONDS must not be negative.")
    if not https and (hsts_seconds or ssl_redirect):
        name = "SECURE_HSTS_SECONDS" if hsts_seconds else "SECURE_SSL_REDIRECT"
        raise ImproperlyConfigured(f"{name} needs an https:// APP_BASE_URL.")
    if hsts_include_subdomains and not hsts_seconds:
        raise ImproperlyConfigured(
            "SECURE_HSTS_INCLUDE_SUBDOMAINS needs SECURE_HSTS_SECONDS.",
        )
    if hsts_preload and not hsts_include_subdomains:
        raise ImproperlyConfigured(
            "SECURE_HSTS_PRELOAD needs SECURE_HSTS_INCLUDE_SUBDOMAINS.",
        )
