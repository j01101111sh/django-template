"""A pytest plugin that keeps tests off the network.

pytest-socket does the blocking. This decides what stays reachable: the servers in
``DATABASE_URL`` and ``REDIS_URL``, and nothing at all with SQLite and no Redis.
"""

import socket
from collections.abc import Mapping
from typing import Any
from urllib.parse import urlsplit

import pytest
from pytest_socket import (
    SocketBlockedError,
    disable_socket,
    is_ipaddress,
    socket_allow_hosts,
)

SERVICE_URLS = ("DATABASE_URL", "REDIS_URL")

_getaddrinfo = socket.getaddrinfo
# Addresses of the allowed hosts, so that each is looked up once.
_resolved: dict[str, set[str]] = {}


def service_hosts(urls: Mapping[str, str]) -> list[str]:
    """Return the hosts of the database and the cache, without repeats."""
    hosts = (urlsplit(urls[name]).hostname for name in SERVICE_URLS)
    return sorted({host for host in hosts if host is not None})


def block_network(hosts: list[str]) -> None:
    """Refuse connections and name lookups, except those for ``hosts``."""
    if not hosts:
        disable_socket(allow_unix_socket=True)
        return

    def guarded_getaddrinfo(host: object, *args: Any, **kwargs: Any) -> object:  # noqa: ANN401  # passed on as they are
        """Look up an allowed host only. pytest-socket would look up any."""
        # An address needs no lookup, and connecting to it is checked separately.
        if host not in hosts and not is_ipaddress(str(host)):
            raise SocketBlockedError(f"A test tried to look up {host!r}.")
        return _getaddrinfo(host, *args, **kwargs)  # ty: ignore[invalid-argument-type]  # an allowed host is text

    socket_allow_hosts(hosts, allow_unix_socket=True, resolution_cache=_resolved)
    socket.getaddrinfo = guarded_getaddrinfo  # ty: ignore[invalid-assignment]  # replaced on purpose


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    """Block the network before the test's fixtures run."""
    from config.env import env

    if item.get_closest_marker("enable_socket") is None:
        block_network(
            service_hosts({name: env.raw(name) or "" for name in SERVICE_URLS}),
        )


@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown() -> None:
    """Allow lookups again. pytest-socket undoes the rest."""
    socket.getaddrinfo = _getaddrinfo
