"""Tests that tests cannot reach the network."""

import socket

import pytest
from pytest_socket import SocketBlockedError, SocketConnectBlockedError

from core.tests.support.network import block_network, service_hosts

# Reserved for documentation, so nothing answers there.
OUTSIDE = ("192.0.2.1", 80)

pytestmark = pytest.mark.filterwarnings("ignore:A test tried to")


def test_a_connection_is_refused() -> None:
    """Whatever database and cache the run uses."""
    with pytest.raises((SocketBlockedError, SocketConnectBlockedError)):
        socket.create_connection(OUTSIDE, timeout=1)


def test_a_name_lookup_is_refused() -> None:
    """A lookup reaches the network too."""
    with pytest.raises(SocketBlockedError):
        socket.getaddrinfo("example.com", 80)


@pytest.mark.enable_socket
def test_only_the_services_stay_reachable() -> None:
    """With a service at an address, that address is all that is allowed."""
    block_network(["127.0.0.1"])
    assert socket.getaddrinfo("127.0.0.1", 80)
    with pytest.raises(SocketBlockedError):
        socket.getaddrinfo("example.com", 80)
    with pytest.raises(SocketConnectBlockedError):
        socket.create_connection(OUTSIDE, timeout=1)


@pytest.mark.enable_socket
def test_a_test_can_ask_for_sockets() -> None:
    """The marker is for a test that runs its own local server."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        socket.create_connection(server.getsockname(), timeout=5).close()


@pytest.mark.parametrize(
    ("urls", "hosts"),
    [
        ({"DATABASE_URL": "sqlite:///db.sqlite3", "REDIS_URL": ""}, []),
        (
            {
                "DATABASE_URL": "postgres://app:pw@db:5432/app",
                "REDIS_URL": "redis://cache:6379/0",
            },
            ["cache", "db"],
        ),
        (
            {
                "DATABASE_URL": "postgres://localhost/app",
                "REDIS_URL": "redis://localhost",
            },
            ["localhost"],
        ),
    ],
)
def test_the_hosts_come_from_the_service_urls(
    urls: dict[str, str],
    hosts: list[str],
) -> None:
    """SQLite without Redis needs none."""
    assert service_hosts(urls) == hosts
