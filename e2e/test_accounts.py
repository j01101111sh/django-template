"""Signing up with an invite, in and out."""

import pytest
from playwright.sync_api import Page, expect

from e2e.conftest import Account
from e2e.support.checks import check_page
from e2e.support.pages import (
    create_invite,
    open_account_menu,
    sign_in,
    sign_in_to_admin,
    visit,
)


@pytest.fixture
def invite(page: Page, admin: Account, new_account: Account) -> str:
    """Return the path of a new invite link, and leave the browser signed out."""
    sign_in_to_admin(page, admin.username, admin.password)
    path = create_invite(page, note=new_account.username)
    page.context.clear_cookies()
    return path


def test_sign_up_then_sign_in_and_out(
    page: Page,
    new_account: Account,
    invite: str,
) -> None:
    """An invited visitor creates an account, uses it, and leaves."""
    visit(page, "/")
    visit(page, invite)
    page.get_by_label("Username").fill(new_account.username)
    page.get_by_label("Email").fill(f"{new_account.username}@example.com")
    page.get_by_label("Password", exact=True).fill(new_account.password)
    page.get_by_label("Password confirmation").fill(new_account.password)
    page.get_by_role("button", name="Create Account").click()
    expect(page).to_have_url("/users/login/")

    sign_in(page, new_account.username, new_account.password)
    open_account_menu(page, new_account.username)
    check_page(page)
    page.get_by_role("link", name="Profile", exact=True).click()
    expect(page).to_have_url(f"/users/{new_account.username}/")
    check_page(page)

    open_account_menu(page, new_account.username)
    page.get_by_role("button", name="Log out").click()
    expect(page).to_have_url("/")
    visit(page, "/users/profile/edit/")
    expect(page.get_by_text("Please login to see this page.")).to_be_visible()


def test_sign_up_shows_what_is_wrong(
    page: Page,
    new_account: Account,
    invite: str,
) -> None:
    """Two different passwords bring the form back with an error."""
    visit(page, invite)
    page.get_by_label("Username").fill(new_account.username)
    page.get_by_label("Password", exact=True).fill(new_account.password)
    page.get_by_label("Password confirmation").fill("something else")
    page.get_by_role("button", name="Create Account").click()
    expect(page.get_by_text("The two password fields")).to_be_visible()
    check_page(page)


def test_sign_in_refuses_a_wrong_password(page: Page, new_account: Account) -> None:
    """Unknown details bring the form back with an error."""
    visit(page, "/users/login/")
    page.get_by_label("Username").fill(new_account.username)
    page.get_by_label("Password").fill(new_account.password)
    page.get_by_role("main").get_by_role("button", name="Log In").click()
    expect(page.get_by_role("alert")).to_contain_text("correct username and password")
    check_page(page)
