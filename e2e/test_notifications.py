"""Getting, reading and switching off notifications."""

from playwright.sync_api import Page, expect

from e2e.conftest import Account
from e2e.support.checks import check_page
from e2e.support.pages import sign_in, sign_up, visit


def test_a_member_reads_a_notification(
    page: Page,
    new_account: Account,
    invite: str,
) -> None:
    """A changed password shows up in the header and in the inbox."""
    sign_up(page, invite, new_account.username, new_account.password)
    sign_in(page, new_account.username, new_account.password)
    visit(page, "/notifications/")
    expect(page.get_by_text("You have no notifications.")).to_be_visible()

    visit(page, "/users/password_change/")
    new = f"{new_account.password}-new"
    page.get_by_label("Old password").fill(new_account.password)
    page.get_by_label("New password", exact=True).fill(new)
    page.get_by_label("New password confirmation").fill(new)
    page.get_by_role("main").get_by_role("button", name="Change Password").click()
    page.get_by_role("link", name="Notifications, 1 unread").click()
    expect(page).to_have_url("/notifications/")
    check_page(page)
    page.get_by_role("button", name="Mark as read: Your password").click()
    expect(page.get_by_role("link", name="Notifications", exact=True)).to_be_visible()
    check_page(page)

    page.get_by_role("link", name="Settings").click()
    check_page(page)
    page.get_by_label("Your password was changed").uncheck()
    page.get_by_role("button", name="Save Changes").click()
    expect(page.get_by_text("Your notification settings are saved.")).to_be_visible()
