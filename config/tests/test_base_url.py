"""Tests for the settings that follow from ``APP_BASE_URL``."""

import pytest

from config.base_url import (
    allowed_hosts,
    parse_base_url,
    parse_extra_hosts,
    trusted_origins,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://www.example.com", "https://www.example.com"),
        (" HTTPS://WWW.Example.com:443/ ", "https://www.example.com"),
        ("http://localhost:8000", "http://localhost:8000"),
        ("http://192.168.1.20:80", "http://192.168.1.20"),
        ("http://[::1]:8000", "http://[::1]:8000"),
    ],
)
def test_base_url_is_put_in_its_shortest_form(raw: str, expected: str) -> None:
    """The result is the origin that browsers send."""
    assert parse_base_url(raw) == expected


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("www.example.com", "http://"),
        ("ftp://example.com", "http://"),
        ("https://", "host name"),
        ("https://*.example.com", "host name"),
        ("https://example.com/app", "path"),
        ("https://example.com?a=1", "path"),
        ("https://user:pass@example.com", "password"),
        ("https://example.com:99999", "port"),
    ],
)
def test_unusable_base_urls_say_why(raw: str, reason: str) -> None:
    """The message names the part to fix."""
    with pytest.raises(ValueError, match=reason):
        parse_base_url(raw)


@pytest.mark.parametrize(
    "raw",
    ["https://a.com", "a.com/path", "*.a.com", ".a.com", "u@a.com", "a.com:x"],
)
def test_extra_hosts_are_plain_hosts(raw: str) -> None:
    """URLs and wildcards are refused."""
    with pytest.raises(ValueError):  # noqa: PT011  # each case has its own message
        parse_extra_hosts(raw)


def test_hosts_and_origins_cover_the_extra_hosts() -> None:
    """Hosts lose their port. Origins get the site's scheme, and its port if none."""
    base = "http://localhost:8000"
    extra = parse_extra_hosts("nas.local, 192.168.1.20:9000, localhost,")
    assert allowed_hosts(base, extra) == ["localhost", "nas.local", "192.168.1.20"]
    assert trusted_origins(base, extra) == [
        "http://localhost:8000",
        "http://nas.local:8000",
        "http://192.168.1.20:9000",
    ]
