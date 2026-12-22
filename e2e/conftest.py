"""Fixtures for the browser tests. See docs/e2e.md."""

import os
import secrets
from collections.abc import Generator
from dataclasses import dataclass
from typing import Any

import pytest
from playwright.sync_api import BrowserContext, Page

from e2e.support.checks import BrowserErrors
from e2e.support.pages import create_invite, sign_in_to_admin

# Every test runs once in each of these windows. 360 px is the narrowest supported.
WINDOWS: dict[str, dict[str, Any]] = {
    "desktop": {"viewport": {"width": 1280, "height": 900}},
    "phone": {
        "viewport": {"width": 360, "height": 800},
        "is_mobile": True,
        "has_touch": True,
    },
}


@dataclass(frozen=True)
class Account:
    """A username and its password."""

    username: str
    password: str


@pytest.fixture(scope="session", params=WINDOWS)
def window(request: pytest.FixtureRequest) -> dict[str, Any]:
    """Return the browser options of the window this test runs in."""
    return WINDOWS[request.param]


@pytest.fixture(scope="session")
def browser_context_args(
    browser_context_args: dict[str, Any],
    window: dict[str, Any],
) -> dict[str, Any]:
    """Open every page in ``window``, with paths relative to the site under test."""
    return {
        **browser_context_args,
        **window,
        "base_url": os.environ["E2E_BASE_URL"],
    }


@pytest.fixture(scope="session")
def browser_type_launch_args(
    browser_type_launch_args: dict[str, Any],
) -> dict[str, Any]:
    """Use the Chromium at ``E2E_CHROMIUM_PATH``, if set, not Playwright's own."""
    path = os.environ.get("E2E_CHROMIUM_PATH", "")
    if path == "":
        return browser_type_launch_args
    return {**browser_type_launch_args, "executable_path": path}


@pytest.fixture(autouse=True)
def browser_errors(context: BrowserContext) -> Generator[BrowserErrors]:
    """Fail the test if the browser reported an error on any of its pages."""
    errors = BrowserErrors()
    errors.watch(context)
    yield errors
    assert not errors.problems, "Browser errors:\n" + "\n".join(errors.problems)


@pytest.fixture(scope="session")
def admin() -> Account:
    """Return the superuser that ``scripts/e2e.sh`` created."""
    return Account(
        os.environ["E2E_ADMIN_USERNAME"],
        os.environ["E2E_ADMIN_PASSWORD"],
    )


@pytest.fixture
def new_account() -> Account:
    """Return a name and password that nobody has signed up with yet."""
    return Account(f"visitor-{secrets.token_hex(4)}", secrets.token_urlsafe(16))


@pytest.fixture
def invite(page: Page, admin: Account, new_account: Account) -> str:
    """Return the path of a new invite link, and leave the browser signed out."""
    sign_in_to_admin(page, admin.username, admin.password)
    path = create_invite(page, note=new_account.username)
    page.context.clear_cookies()
    return path
