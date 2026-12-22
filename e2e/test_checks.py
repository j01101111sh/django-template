"""Tests that the checks notice problems, so that a pass means something."""

import pytest
from playwright.sync_api import Page

from e2e.support.checks import (
    BrowserErrors,
    accessibility_problems,
    check_page,
    sideways_overflow,
)
from e2e.support.pages import visit


@pytest.mark.parametrize(
    ("script", "expected"),
    [
        ("console.error('broken widget')", "broken widget"),
        ("setTimeout(() => { throw new Error('uncaught') })", "uncaught"),
        ("fetch('/no-such-page/')", "404"),
        (
            "document.body.append(Object.assign("
            "document.createElement('script'), {textContent: 'let a = 1'}))",
            "Content Security Policy",
        ),
    ],
    ids=["console", "exception", "request", "policy"],
)
def test_browser_errors_are_noticed(
    page: Page,
    browser_errors: BrowserErrors,
    script: str,
    expected: str,
) -> None:
    """Console errors, exceptions, failed requests and blocked scripts all count."""
    visit(page, "/")
    with (
        page.expect_event("console")
        if expected != "uncaught"
        else (page.expect_event("pageerror"))
    ):
        page.evaluate(f"() => {{ {script} }}")
    assert len(browser_errors.problems) == 1
    assert expected in browser_errors.problems.pop()


def test_accessibility_problems_are_noticed(page: Page) -> None:
    """A field without a label fails the page check."""
    visit(page, "/")
    page.evaluate(
        "document.querySelector('main').append(document.createElement('input'))",
    )
    assert any("label" in problem for problem in accessibility_problems(page))
    with pytest.raises(AssertionError, match="axe on"):
        check_page(page)


def test_a_page_that_is_too_wide_is_noticed(page: Page) -> None:
    """Content wider than the window is measured."""
    visit(page, "/")
    page.evaluate("document.querySelector('main').style.minWidth = '3000px'")
    assert sideways_overflow(page) > 0
