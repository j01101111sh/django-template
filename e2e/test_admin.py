"""The admin and the operations dashboard."""

import pytest
from playwright.sync_api import Page, expect

from e2e.conftest import Account
from e2e.support.checks import check_page
from e2e.support.pages import (
    open_account_menu,
    sign_in,
    sign_in_to_admin,
    visit,
)

ADMIN_PAGES = [
    "/admin/blog/post/",
    "/admin/accounts/user/",
    "/admin/accounts/user/add/",
    "/admin/accounts/accountevent/",
    "/admin/accounts/invite/",
    "/admin/accounts/invite/add/",
    "/admin/core/sitesetting/",
    "/admin/password_change/",
]


def test_staff_can_open_the_admin(page: Page, admin: Account) -> None:
    """Every kind of admin page works for a superuser."""
    sign_in_to_admin(page, admin.username, admin.password)
    for path in ADMIN_PAGES:
        visit(page, path)
    page.goto("/admin/accounts/user/")
    page.get_by_role("row", name=admin.username).get_by_role("link").click()
    expect(page.get_by_role("heading", name="Change user")).to_be_visible()
    check_page(page)


def test_staff_can_open_the_operations_dashboard(page: Page, admin: Account) -> None:
    """The menu leads to the dashboard, and each panel refreshes in place."""
    sign_in(page, admin.username, admin.password)
    open_account_menu(page, admin.username)
    # The menu holds the only visible link of this name.
    page.get_by_role("link", name="Operations").click()
    expect(page.get_by_role("heading", name="Operations", exact=True)).to_be_visible()
    check_page(page)
    panels = page.locator("[data-ops-panel]")
    assert panels.count() >= 3
    for panel in panels.all():
        expect(panel).not_to_contain_text("could not be loaded")
    # Fires the event that the timer does, instead of waiting for it.
    with page.expect_response("**/ops/panels/readiness/") as refresh:
        page.locator("#panel-readiness").dispatch_event("every")
    assert refresh.value.ok
    expect(page.locator("#panel-readiness")).to_contain_text("Database")
    expect(panels).to_have_count(panels.count())
    check_page(page)


@pytest.mark.parametrize("path", ["/admin/", "/admin/blog/post/"])
def test_visitors_have_to_sign_in(page: Page, path: str) -> None:
    """The admin shows a visitor nothing but its sign-in page."""
    visit(page, path)
    expect(page).to_have_url(f"/admin/login/?next={path}")
