"""Find the address that a request came from."""

from ipaddress import IPv6Address, ip_address

from django.conf import settings
from django.http import HttpRequest


def _parse(text: str) -> str | None:
    """Return ``text`` as a plain address, or ``None`` if it is not one."""
    try:
        address = ip_address(text.strip())
    except ValueError:
        return None
    if isinstance(address, IPv6Address) and address.ipv4_mapped is not None:
        # How a server that listens on [::] sees an IPv4 client.
        address = address.ipv4_mapped
    return str(address)


def client_ip(request: HttpRequest) -> str | None:
    """Return the visitor's address, or ``None`` if it cannot be known.

    Behind a proxy every request comes from the proxy, so the address is read from the
    header named by ``CLIENT_IP_HEADER``. In a list, the last entry is the one that the
    proxy itself added; a visitor can make up the ones before it.
    """
    if settings.CLIENT_IP_HEADER:
        value = request.headers.get(settings.CLIENT_IP_HEADER, "")
        return _parse(value.rpartition(",")[2])
    if settings.SECURE_PROXY_SSL_HEADER:
        return None
    return _parse(request.META.get("REMOTE_ADDR", ""))
