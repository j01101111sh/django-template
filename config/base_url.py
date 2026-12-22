"""Derive the settings that depend on the site's address from ``APP_BASE_URL``.

The parsers raise ``ValueError``, which ``config.env`` turns into a startup error that
names the variable. See docs/base-url.md.
"""

import ipaddress
import re
from collections.abc import Sequence
from urllib.parse import SplitResult, urlsplit

DEFAULT_BASE_URL = "http://localhost:8000"

_DEFAULT_PORTS = {"http": 80, "https": 443}
_HOST_NAME = re.compile(
    r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*",
)


def _host_and_port(parts: SplitResult) -> tuple[str, int | None]:
    """Return the host as Django compares it, and the port if there is one."""
    host = parts.hostname or ""
    try:
        port = parts.port
    except ValueError:
        raise ValueError("the port must be a number up to 65535") from None
    if ":" in host:
        return f"[{ipaddress.IPv6Address(host)}]", port
    if not _HOST_NAME.fullmatch(host):
        raise ValueError("it needs a host name or IP address, without wildcards")
    return host, port


def _origin(scheme: str, host: str, port: int | None) -> str:
    """Return the origin as browsers send it, which leaves out a default port."""
    suffix = "" if port in (None, _DEFAULT_PORTS[scheme]) else f":{port}"
    return f"{scheme}://{host}{suffix}"


def parse_base_url(raw: str) -> str:
    """Return the address ``raw`` in its shortest form, without a final slash.

    Raises:
        ValueError: If ``raw`` is not the root address of a site.
    """
    parts = urlsplit(raw.strip())
    if parts.scheme not in _DEFAULT_PORTS:
        raise ValueError("it must start with http:// or https://")
    if "@" in parts.netloc:
        raise ValueError("it must not contain a user name or password")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise ValueError("it must end after the host and port, without a path")
    return _origin(parts.scheme, *_host_and_port(parts))


def parse_extra_hosts(raw: str) -> list[str]:
    """Return the comma-separated hosts in ``raw``, each with an optional port.

    Raises:
        ValueError: If an entry is a URL, a wildcard or otherwise not a host.
    """
    hosts: list[str] = []
    for entry in (item.strip() for item in raw.split(",")):
        if not entry:
            continue
        if re.search(r"[/@?#]", entry):
            raise ValueError("list hosts such as www.example.com, not URLs")
        host, port = _host_and_port(urlsplit(f"//{entry}"))
        hosts.append(host if port is None else f"{host}:{port}")
    return hosts


def is_https(base_url: str) -> bool:
    """Return whether people reach the site over HTTPS."""
    return base_url.startswith("https://")


def allowed_hosts(base_url: str, extra_hosts: Sequence[str]) -> list[str]:
    """Return ``ALLOWED_HOSTS``: every host without its port, once."""
    urls = [urlsplit(base_url), *(urlsplit(f"//{host}") for host in extra_hosts)]
    return list(dict.fromkeys(_host_and_port(parts)[0] for parts in urls))


def trusted_origins(base_url: str, extra_hosts: Sequence[str]) -> list[str]:
    """Return ``CSRF_TRUSTED_ORIGINS``: one origin per host, with the site's scheme.

    An extra host without a port is taken to use the site's own port.
    """
    base = urlsplit(base_url)
    origins = [base_url]
    for entry in extra_hosts:
        host, port = _host_and_port(urlsplit(f"//{entry}"))
        origins.append(_origin(base.scheme, host, port or base.port))
    return list(dict.fromkeys(origins))
