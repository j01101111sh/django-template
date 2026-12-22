"""System checks for the accounts app."""

from collections.abc import Sequence

from django.apps import AppConfig
from django.conf import settings
from django.core.checks import CheckMessage, Tags, Warning, register


@register(Tags.security, deploy=True)
def check_client_ip_header(
    app_configs: Sequence[AppConfig] | None,
    **kwargs: object,
) -> list[CheckMessage]:
    """Warn that an HTTPS site cannot tell its visitors' addresses apart."""
    if settings.CLIENT_IP_HEADER or not settings.SECURE_PROXY_SSL_HEADER:
        return []
    return [
        Warning(
            "CLIENT_IP_HEADER is not set, so failed sign-ins are not limited per IP "
            "address, open sign-up has one limit for all visitors, and the audit log "
            "has no addresses.",
            hint="Set it to the header in which your proxy passes on the visitor's "
            "address. See docs/accounts.md.",
            id="accounts.W001",
        ),
    ]
