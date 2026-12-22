"""Tests for the admin path and the HTTPS options."""

import pytest
from django.core.exceptions import ImproperlyConfigured

from config.hardening import check_https_options, parse_admin_url, parse_header_name


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("admin/", "admin/"), ("/staff-7f3k", "staff-7f3k/"), ("a/b_2/", "a/b_2/")],
)
def test_admin_url_gets_one_final_slash(raw: str, expected: str) -> None:
    """Slashes at either end are optional."""
    assert parse_admin_url(raw) == expected


@pytest.mark.parametrize("raw", ["/", "a//b", "a b", "<str:x>/", "../admin", "a?b"])
def test_admin_url_refuses_what_a_pattern_cannot_match(raw: str) -> None:
    """An empty path would also hide the rest of the site."""
    with pytest.raises(ValueError, match="letters, digits"):
        parse_admin_url(raw)


def _check(
    *,
    https: bool = True,
    seconds: int = 0,
    subdomains: bool = False,
    preload: bool = False,
    redirect: bool = False,
) -> None:
    """Call ``check_https_options`` with everything off by default."""
    check_https_options(
        https=https,
        hsts_seconds=seconds,
        hsts_include_subdomains=subdomains,
        hsts_preload=preload,
        ssl_redirect=redirect,
    )


def test_consistent_https_options_pass() -> None:
    """All off, all on, and any prefix of the HSTS options are fine."""
    _check(https=False)
    _check()
    _check(seconds=3600)
    _check(seconds=3600, subdomains=True, preload=True, redirect=True)


def test_contradictions_name_the_variable() -> None:
    """Each error says which variable to change."""
    with pytest.raises(ImproperlyConfigured, match="SECURE_HSTS_SECONDS must not"):
        _check(seconds=-1)
    with pytest.raises(ImproperlyConfigured, match="SECURE_HSTS_SECONDS needs an"):
        _check(https=False, seconds=3600)
    with pytest.raises(ImproperlyConfigured, match="SECURE_SSL_REDIRECT needs an"):
        _check(https=False, redirect=True)
    with pytest.raises(ImproperlyConfigured, match="INCLUDE_SUBDOMAINS needs"):
        _check(subdomains=True)
    with pytest.raises(ImproperlyConfigured, match="PRELOAD needs"):
        _check(seconds=3600, preload=True)


def test_a_header_name_is_checked() -> None:
    """A header's value in place of its name is refused at startup."""
    assert parse_header_name(" X-Real-IP ") == "X-Real-IP"
    with pytest.raises(ValueError, match="name of a header"):
        parse_header_name("192.0.2.1")
