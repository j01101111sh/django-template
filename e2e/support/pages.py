"""Steps that several tests share."""

from playwright.sync_api import Page, expect

from e2e.support.checks import check_page


def visit(page: Page, path: str) -> None:
    """Open ``path`` and check the page."""
    response = page.goto(path)
    assert response is not None
    assert response.ok, f"{path} answered {response.status}"
    check_page(page)


def open_account_menu(page: Page, username: str) -> None:
    """Open the menu with the account links, wherever this window size puts it."""
    small_screen_menu = page.get_by_role("button", name="Open menu")
    if small_screen_menu.is_visible():
        small_screen_menu.click()
    else:
        page.get_by_role("button", name=f"Account menu for {username}").click()
    expect(page.get_by_role("button", name="Log out")).to_be_visible()


def sign_in(page: Page, username: str, password: str) -> None:
    """Sign in on the site's own page."""
    visit(page, "/users/login/")
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password").fill(password)
    page.get_by_role("main").get_by_role("button", name="Log In").click()
    expect(page).to_have_url("/")


def sign_in_to_admin(page: Page, username: str, password: str) -> None:
    """Sign in on the admin's page, and stop at the admin's home page."""
    visit(page, "/admin/")
    page.get_by_label("Username").fill(username)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()
    expect(page.get_by_role("heading", name="Site administration")).to_be_visible()
    check_page(page)
