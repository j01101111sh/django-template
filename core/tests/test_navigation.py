"""Tests for the main navigation."""

import pytest

from core.services.navigation import NavEntry, build_nav, is_current


@pytest.mark.parametrize(
    ("url", "path", "expected"),
    [
        ("/blog/", "/blog/", True),
        ("/blog/", "/blog/a-post/", True),
        ("/blog/", "/blog-archive/", False),
        ("/", "/", True),
        ("/", "/blog/", False),
    ],
)
def test_is_current(url: str, path: str, expected: bool) -> None:
    """A link is current on its page and pages below it, and ``/`` only on itself."""
    assert is_current(url, path) is expected


def test_build_nav_marks_the_current_page() -> None:
    """The configured links come in order, with the current one marked."""
    items = build_nav("/blog/a-post/", {"announcements": True})
    assert [(item.label, item.url, item.current) for item in items] == [
        ("Home", "/", False),
        ("Announcements", "/blog/", True),
    ]


def test_build_nav_hides_a_feature_that_is_off() -> None:
    """A link disappears with its feature."""
    assert [item.label for item in build_nav("/", {"announcements": False})] == ["Home"]


def test_build_nav_skips_a_missing_url() -> None:
    """Removing an app does not break every page."""
    assert build_nav("/", {}, (NavEntry(label="Gone", url_name="gone:list"),)) == []
