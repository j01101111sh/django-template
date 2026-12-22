"""Tests for finding a visitor's address."""

import pytest
from django.test import RequestFactory
from pytest_django.fixtures import SettingsWrapper

from accounts.checks import check_client_ip_header
from accounts.services.client_ip import client_ip

PROXY_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


@pytest.mark.parametrize(
    ("remote_addr", "expected"),
    [
        ("192.0.2.1", "192.0.2.1"),
        ("::ffff:192.0.2.1", "192.0.2.1"),
        ("2001:DB8::1", "2001:db8::1"),
        ("", None),
        ("unix:", None),
    ],
)
def test_the_connection_gives_the_address_without_a_proxy(
    remote_addr: str,
    expected: str | None,
) -> None:
    """The address comes back in one form, and anything else as ``None``."""
    request = RequestFactory().get("/", REMOTE_ADDR=remote_addr)
    assert client_ip(request) == expected


def test_a_proxy_header_is_ignored_unless_it_is_configured() -> None:
    """A visitor cannot choose an address by sending the header."""
    request = RequestFactory().get("/", headers={"X-Forwarded-For": "198.51.100.9"})
    assert client_ip(request) == "127.0.0.1"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("198.51.100.9", "198.51.100.9"),
        ("203.0.113.5, 198.51.100.9", "198.51.100.9"),
        ("198.51.100.9, nonsense", None),
        ("", None),
    ],
)
def test_the_configured_header_gives_the_last_address(
    settings: SettingsWrapper,
    value: str,
    expected: str | None,
) -> None:
    """Only the proxy's own entry counts, never one that the visitor made up."""
    settings.CLIENT_IP_HEADER = "X-Forwarded-For"
    request = RequestFactory().get("/", headers={"X-Forwarded-For": value})
    assert client_ip(request) == expected


def test_the_address_is_unknown_behind_an_unnamed_proxy(
    settings: SettingsWrapper,
) -> None:
    """The proxy's own address is not used, or one visitor could lock out all."""
    settings.SECURE_PROXY_SSL_HEADER = PROXY_HEADER
    assert client_ip(RequestFactory().get("/")) is None


@pytest.mark.parametrize(
    ("header", "proxy", "warned"),
    [("", None, False), ("", PROXY_HEADER, True), ("X-Real-IP", PROXY_HEADER, False)],
)
def test_the_deploy_check_asks_for_the_header(
    settings: SettingsWrapper,
    header: str,
    proxy: tuple[str, str] | None,
    warned: bool,
) -> None:
    """Only an HTTPS site without the header gets the warning."""
    settings.CLIENT_IP_HEADER = header
    settings.SECURE_PROXY_SSL_HEADER = proxy
    found = [message.id for message in check_client_ip_header(None)]
    assert found == (["accounts.W001"] if warned else [])
