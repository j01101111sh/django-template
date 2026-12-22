"""Tests for the content security policy."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.test import Client

from config.csp import content_security_policy

BASE_DIR = Path(settings.BASE_DIR)
HEADER = "Content-Security-Policy"


def test_policy_allows_nothing_inline_and_no_other_site() -> None:
    """Every source is this site, a nonce or nothing."""
    sources = {source for part in content_security_policy().values() for source in part}
    assert {str(source) for source in sources} == {
        "'self'",
        "'none'",
        "<CSP_NONCE_SENTINEL>",
    }


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/", "/admin/login/", "/no-such-page/"])
def test_every_page_sends_the_policy(path: str, client: Client) -> None:
    """The site, the admin and error pages are covered."""
    policy = client.get(path)[HEADER]
    assert "default-src 'self'" in policy
    assert "frame-ancestors 'none'" in policy
    assert "unsafe" not in policy


def test_templates_have_nothing_inline() -> None:
    """The policy would block inline scripts, styles and event handlers."""
    inline = re.compile(r"<style|<script(?![^>]*\ssrc=)|\sstyle=|\son[a-z]+=", re.I)
    for path in (BASE_DIR / "templates").rglob("*.html"):
        assert not inline.search(path.read_text(encoding="utf-8")), path
